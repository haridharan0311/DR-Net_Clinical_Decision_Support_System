import torch
import torch.nn as nn
import timm
import math

# ============================================================
# UTILITY MODULES
# ============================================================

class CascadeLoss(nn.Module):
    def __init__(self):
        super().__init__()
        self.bce = nn.BCEWithLogitsLoss()

    def forward(self, s1, s2, s3, y):
        y1 = (y >= 1).float()
        y2 = (y >= 2).float()
        y3 = (y >= 4).float()
        loss1 = self.bce(s1.view(-1), y1)
        loss2 = self.bce(s2.view(-1), y2)
        loss3 = self.bce(s3.view(-1), y3)
        return loss1 + loss2 + loss3

class BinaryCascade(nn.Module):
    def __init__(self, feat_dim):
        super().__init__()
        self.stage1 = nn.Linear(feat_dim, 1)
        self.stage2 = nn.Linear(feat_dim, 1)
        self.stage3 = nn.Linear(feat_dim, 1)

    def forward(self, x):
        s1 = self.stage1(x)
        s2 = self.stage2(x)
        s3 = self.stage3(x)
        return s1, s2, s3

class LesionNodeExtractor(nn.Module):
    def __init__(self, num_nodes=32):
        super().__init__()
        self.num_nodes = num_nodes

    def forward(self, feat_map):
        B, C, H, W = feat_map.shape
        score_map = feat_map.pow(2).sum(1)
        score_map_flat = score_map.view(B, -1)

        # Ensure k doesn't exceed available pixels
        k = min(self.num_nodes, H * W)
        topk_scores, topk_idx = torch.topk(score_map_flat, k, dim=1)

        feat_flat = feat_map.view(B, C, -1)
        idx_expand = topk_idx.unsqueeze(1).expand(-1, C, -1)
        node_feats = torch.gather(feat_flat, 2, idx_expand).permute(0, 2, 1)

        # Spatial coords
        ys = (topk_idx // W).float() / (H - 1 + 1e-5)
        xs = (topk_idx % W).float() / (W - 1 + 1e-5)
        coords = torch.stack([xs, ys], dim=-1)

        return node_feats, coords, topk_scores

class SimpleGraphAttention(nn.Module):
    def __init__(self, dim, num_heads=4):
        super().__init__()
        self.attn = nn.MultiheadAttention(dim, num_heads, batch_first=True)
        self.norm = nn.LayerNorm(dim)
        self.ff = nn.Sequential(
            nn.LayerNorm(dim),
            nn.Linear(dim, dim * 4),
            nn.GELU(),
            nn.Linear(dim * 4, dim),
        )

    def forward(self, x):
        x = self.norm(x + self.attn(x, x, x)[0])
        return x + self.ff(x)

class DRDecisionFusion(nn.Module):
    def __init__(self, dim, num_heads=4, n_layers=2):
        super().__init__()
        self.layers = nn.ModuleList([
            nn.MultiheadAttention(dim, num_heads, batch_first=True) for _ in range(n_layers)
        ])
        self.norms = nn.ModuleList([nn.LayerNorm(dim) for _ in range(n_layers)])

    def forward(self, decision_token, context_tokens):
        x = decision_token
        for attn, norm in zip(self.layers, self.norms):
            x = norm(x + attn(query=x, key=context_tokens, value=context_tokens)[0])
        return x

class OrdinalHead(nn.Module):
    def __init__(self, feat_dim):
        super().__init__()
        self.heads = nn.ModuleList([nn.Linear(feat_dim, 1) for _ in range(4)])
    def forward(self, x):
        return [head(x) for head in self.heads]

# ============================================================
# MAIN MODEL CLASS
# ============================================================

class LGMaeDRNet(nn.Module):
    def __init__(self, backbone_name="swin_base_patch4_window12_384", num_classes=5, num_lesion_nodes=32, img_size=384):
        super().__init__()
        self.backbone = timm.create_model(backbone_name, pretrained=False, num_classes=0, img_size=img_size)

        # Auto-detect feature dimension
        with torch.no_grad():
            dummy = torch.randn(1, 3, img_size, img_size)
            feats = self.backbone.forward_features(dummy)
            if isinstance(feats, dict): feats = feats['x']
            self.feat_dim = feats.shape[-1]

        self.num_lesion_nodes = num_lesion_nodes
        self.node_extractor = LesionNodeExtractor(num_lesion_nodes)
        self.graph_attn = SimpleGraphAttention(self.feat_dim)
        self.decision_token = nn.Parameter(torch.zeros(1, 1, self.feat_dim))
        nn.init.trunc_normal_(self.decision_token, std=0.02)

        self.fusion = DRDecisionFusion(self.feat_dim)
        self.head_5cls = nn.Linear(self.feat_dim, num_classes)
        self.head_bin = nn.Linear(self.feat_dim, 1)
        self.ordinal_heads = OrdinalHead(self.feat_dim)
        self.cascade = BinaryCascade(self.feat_dim)

        self.coord_mlp = nn.Sequential(
            nn.Linear(2, self.feat_dim),
            nn.GELU(),
            nn.Linear(self.feat_dim, self.feat_dim),
        )

    def forward(self, x):
        tokens = self.backbone.forward_features(x)
        if isinstance(tokens, dict): tokens = tokens['x']

        # Robust shape handling
        if tokens.ndim == 4:
            B, H, W, C = tokens.shape
            spatial = tokens.view(B, H * W, C)
        elif tokens.ndim == 3:
            spatial = tokens
            B, L, C = spatial.shape
            size = int(math.sqrt(L))
            H = W = size
        else:
            raise ValueError(f"Unexpected token shape: {tokens.shape}")

        B, L, C = spatial.shape
        feat_map = spatial.transpose(1, 2).reshape(B, C, H, W)

        node_feats, coords, _ = self.node_extractor(feat_map)
        node_feats = node_feats + self.coord_mlp(coords)
        node_feats = self.graph_attn(node_feats)

        global_token = spatial.mean(dim=1, keepdim=True)
        graph_token = node_feats.mean(dim=1, keepdim=True)
        context = torch.cat([global_token, graph_token, node_feats], dim=1)

        dec_tok = self.decision_token.expand(B, -1, -1)
        fused = self.fusion(dec_tok, context).squeeze(1)

        return (
            self.head_5cls(fused),
            self.ordinal_heads(fused),
            self.head_bin(fused).squeeze(1),
            self.cascade(fused)
        )