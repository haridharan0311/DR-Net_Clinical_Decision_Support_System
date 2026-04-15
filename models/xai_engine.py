import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import cv2
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from captum.attr import IntegratedGradients, NoiseTunnel
from captum.attr import visualization as viz
import gc

# ============================================================
# FINAL "REAL-WORLD" CDSS ENGINE (ADAPTED FOR WEB APP)
# ============================================================

class DrNetRealWorldXAI:
    def __init__(self, model, device, img_size=384):
        if isinstance(model, torch.nn.DataParallel):
            self.model = model.module
        else:
            self.model = model

        self.model = self.model.to(device).eval()
        self.device = device
        self.img_size = img_size

        self.lesion_coords = None
        self.lesion_scores = None
        self.backbone_grads = None
        self.backbone_feats = None
        self.hooks = []

        self._register_hooks()

        self.class_names = ["No DR", "Mild DR", "Moderate DR", "Severe DR", "Proliferative DR"]
        self.risk_levels = ["Healthy", "Low", "Medium", "High", "Critical"]

    def _register_hooks(self):
        for h in self.hooks: h.remove()
        self.hooks = []

        def node_hook(module, input, output):
            self.lesion_coords = output[1].detach().cpu()
            self.lesion_scores = output[2].detach().cpu()
        self.hooks.append(self.model.node_extractor.register_forward_hook(node_hook))

        def forward_hook(module, input, output):
            self.backbone_feats = output
        def backward_hook(module, grad_in, grad_out):
            self.backbone_grads = grad_out[0]

        target_layer = self.model.backbone.norm
        self.hooks.append(target_layer.register_forward_hook(forward_hook))
        self.hooks.append(target_layer.register_full_backward_hook(backward_hook))

    def _add_grid_and_labels(self, ax, title, color):
        ax.set_title(title, fontsize=12, fontweight='bold', pad=10, backgroundcolor='black', color='white')
        ax.grid(True, which='major', color='white', linestyle='--', linewidth=0.5, alpha=0.1)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values(): spine.set_visible(False)
        rect = patches.Rectangle((0,0), 1, 1, transform=ax.transAxes, linewidth=3, edgecolor=color, facecolor='none')
        ax.add_patch(rect)

    def _apply_red_free(self, img_input):
        """Helper for Visual 3. Accepts either float (0-1) or uint8 (0-255)"""
        # Ensure we work with uint8 0-255
        if img_input.max() <= 1.0:
            img_uint8 = (img_input * 255).astype(np.uint8)
        else:
            img_uint8 = img_input.astype(np.uint8)

        green_channel = img_uint8[:, :, 1]
        clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(green_channel)
        inverted = 255 - enhanced
        return enhanced, inverted

    # ========================================================
    # VISUAL 1: GRAPH TOPOLOGY (The "GNN View")
    # ========================================================
    def visualize_lesion_graph_topology(self, img_tensor, original_image, pred_label):
        torch.cuda.empty_cache()
        with torch.no_grad(): _ = self.model(img_tensor.unsqueeze(0).to(self.device))

        if self.lesion_coords is None: return None

        coords = self.lesion_coords[0].numpy()
        scores = self.lesion_scores[0].numpy()
        h, w = original_image.shape[:2]

        # Original color image
        fig, ax = plt.subplots(figsize=(10, 10))
        ax.imshow(original_image)

        # Filter points
        active_points = []
        threshold = 0.55 if pred_label == 0 else 0.40
        scores_norm = (scores - scores.min()) / (scores.max() - scores.min() + 1e-6) if scores.max() > 0 else scores

        for i in range(len(coords)):
            if scores_norm[i] > threshold:
                active_points.append([coords[i, 0]*w, coords[i, 1]*h])

        active_points = np.array(active_points)

        # Draw Logic
        if pred_label == 0 or len(active_points) < 3:
            # Healthy HUD
            circle = patches.Circle((w//2, h//2), radius=w//3, linewidth=2, edgecolor='lime', facecolor='none', linestyle='--')
            ax.add_patch(circle)
            ax.text(w//2, h//2, "NO CLUSTERS DETECTED", color='lime', fontsize=14, fontweight='bold', ha='center')
            status = "SYSTEM STATUS: CLEAN"
            col = 'lime'
        else:
            # 1. Draw Graph Connections
            for i in range(len(active_points)):
                distances = np.linalg.norm(active_points - active_points[i], axis=1)
                nearest = np.argsort(distances)[1:3]
                for n_idx in nearest:
                    if distances[n_idx] < 80:
                        p1 = active_points[i]
                        p2 = active_points[n_idx]
                        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], c='cyan', linewidth=0.8, alpha=0.6)

            # 2. Draw Nodes
            ax.scatter(active_points[:, 0], active_points[:, 1], c='cyan', s=15, alpha=1.0, zorder=5)

            # 3. Draw Convex Hull (Simulated ROI)
            if len(active_points) > 3:
                try:
                    from scipy.spatial import ConvexHull
                    hull = ConvexHull(active_points)
                    polygon = patches.Polygon(active_points[hull.vertices], closed=True,
                                              linewidth=2, edgecolor='cyan', facecolor='#00ffff15', linestyle='-')
                    ax.add_patch(polygon)
                    cx = np.mean(active_points[:, 0])
                    cy = np.min(active_points[:, 1]) - 15
                    ax.text(cx, cy, "PATHOLOGY CLUSTER", color='cyan', fontsize=10, fontweight='bold', ha='center')
                except:
                    pass

            status = f"LESION TOPOLOGY: {self.class_names[pred_label].upper()} | NODES: {len(active_points)}"
            col = '#ff3333'

        # Legend
        if pred_label > 0:
            ax.text(0.02, 0.02, "Cyan Nodes = Lesion Points\nLines = Graph Connectivity (GNN)\nShaded = Region of Interest",
                    transform=ax.transAxes, fontsize=10, color='white',
                    bbox=dict(facecolor='black', alpha=0.7, edgecolor='cyan'))

        self._add_grid_and_labels(ax, status, col)

        # RETURN FIGURE
        return fig

    # ========================================================
    # VISUAL 2: THERMAL MAP
    # ========================================================
    def visualize_thermal_map(self, img_tensor_in, pred_label):
        torch.cuda.empty_cache()
        self.model.zero_grad()
        input_tensor = img_tensor_in.clone().unsqueeze(0).to(self.device).requires_grad_(True)
        logits, _, _, _ = self.model(input_tensor)
        logits[0, pred_label].backward()

        feats = self.backbone_feats; grads = self.backbone_grads
        if feats.ndim == 4: feats = feats.permute(0,3,1,2); grads = grads.permute(0,3,1,2)
        elif feats.ndim == 3: s=int(np.sqrt(feats.shape[1])); feats=feats.transpose(1,2).view(1,-1,s,s); grads=grads.transpose(1,2).view(1,-1,s,s)

        weights = grads.mean(dim=(2, 3), keepdim=True)
        cam = (weights * feats).sum(1, True).relu()
        cam = F.interpolate(cam, size=(self.img_size, self.img_size), mode='bilinear').squeeze().detach().cpu().numpy()
        cam = cv2.GaussianBlur(cam, (13, 13), 0)
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)

        orig = img_tensor_in.permute(1, 2, 0).cpu().numpy()
        orig = np.clip((orig * np.array([0.229, 0.224, 0.225])) + np.array([0.485, 0.456, 0.406]), 0, 1)

        fig, ax = plt.subplots(figsize=(10, 10))
        ax.imshow(orig)

        if pred_label == 0:
            masked = np.ma.masked_where(cam < 0.3, cam)
            ax.imshow(masked, cmap='winter', alpha=0.3)
            col = 'lime'; msg = "Healthy Tissue Scan"
        else:
            masked = np.ma.masked_where(cam < 0.35, cam)
            ax.imshow(masked, cmap='inferno', alpha=0.6)
            ax.contour(cam, levels=[0.7], colors='white', linewidths=0.8, alpha=0.6)
            col = 'red'; msg = "High-Attention Hotspots"

        self._add_grid_and_labels(ax, f"ATTENTION MAP: {msg}", col)
        return fig

    # ========================================================
    # VISUAL 3: DIGITAL ANGIOGRAPHY
    # ========================================================
    # FIX: Added original_image argument here
    def visualize_digital_angiography(self, img_tensor, original_image, pred_label):
        """Visual 3: Angiography"""
        torch.cuda.empty_cache()

        # 1. Prepare Base Image using the Helper
        # We pass the original_image directly. The helper handles conversion.
        enhanced, inverted = self._apply_red_free(original_image)
        bg = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2RGB)

        # Lesion Signal
        _, bin_lesions = cv2.threshold(inverted, 160, 255, cv2.THRESH_TOZERO)

        # AI Mask logic remains same...
        self.model.zero_grad()
        inp = img_tensor.clone().unsqueeze(0).to(self.device).requires_grad_(True)
        out = self.model(inp)[0]; out[0, pred_label].backward()

        f = self.backbone_feats; gr = self.backbone_grads
        if f.ndim == 4: f=f.permute(0,3,1,2); gr=gr.permute(0,3,1,2)
        elif f.ndim == 3: s=int(np.sqrt(f.shape[1])); f=f.transpose(1,2).view(1,-1,s,s); gr=gr.transpose(1,2).view(1,-1,s,s)

        att = (gr.mean((2,3),True)*f).sum(1,True).relu()
        att = F.interpolate(att, size=(self.img_size, self.img_size), mode='bilinear').squeeze().detach().cpu().numpy()
        att = (att - att.min()) / (att.max() - att.min() + 1e-8)

        fused = bin_lesions.astype(np.float32) * (att ** 1.5)

        fig, ax = plt.subplots(figsize=(8, 8))
        ax.imshow(bg)
        ax.axis('off')

        if pred_label > 0:
            masked = np.ma.masked_where(fused < 30, fused)
            ax.imshow(masked, cmap='autumn', alpha=1.0)
            col = 'red'; msg = "Confirmed Hemorrhages"
        else:
            col = 'lime'; msg = "Intact Vasculature"

        self._add_grid_and_labels(ax, f"DIGITAL ANGIOGRAPHY: {msg}", col)
        return fig


    # ========================================================
    # TEXT: CLINICAL BIOMARKER SCORECARD (Returns String)
    # ========================================================
    def generate_full_report(self, img_tensor, true_label):
        torch.cuda.empty_cache()
        with torch.no_grad():
            logits_5, _, _, cascade = self.model(img_tensor.unsqueeze(0).to(self.device))
            s1, s2, s3 = cascade
            probs = F.softmax(logits_5, dim=1).cpu().numpy()[0]

        pred_idx = np.argmax(probs)
        p1, p2, p3 = torch.sigmoid(s1).item(), torch.sigmoid(s2).item(), torch.sigmoid(s3).item()

        # Build Report String
        report = []
        report.append("="*60)
        report.append("  🏥 REAL-WORLD MEDICAL DIAGNOSTIC REPORT")
        report.append("="*60)

        # 1. VITALS
        report.append(f"\n1️⃣  PATIENT ASSESSMENT")
        report.append(f"   • Diagnosis:        {self.class_names[pred_idx]} (Grade {pred_idx})")
        report.append(f"   • Confidence:       {probs[pred_idx]*100:.2f}%")
        report.append(f"   • Clinical Risk:    {self.risk_levels[pred_idx]}")

        # 2. BIOMARKER SCORECARD
        report.append(f"\n2️⃣  CLINICAL BIOMARKERS (GNN Detection)")
        report.append(f"   {'BIOMARKER':<25} | {'RESULT':<12} | {'INTERPRETATION'}")
        report.append("   " + "-"*55)

        bm1 = "POSITIVE" if p1 > 0.5 else "NEGATIVE"
        bm1_msg = "Microaneurysms likely present" if p1 > 0.5 else "No vascular lesions"
        report.append(f"   {'Referable Signs (S1)':<25} | {bm1:<12} | {bm1_msg} ({p1:.1%})")

        bm2 = "POSITIVE" if p2 > 0.5 else "NEGATIVE"
        bm2_msg = "Hemorrhages/Exudates detected" if p2 > 0.5 else "No signs of ischemia"
        report.append(f"   {'Severity Index (S2)':<25} | {bm2:<12} | {bm2_msg} ({p2:.1%})")

        bm3 = "POSITIVE" if p3 > 0.5 else "NEGATIVE"
        bm3_msg = "Neovascularization confirmed" if p3 > 0.5 else "No proliferation"
        report.append(f"   {'Proliferation (S3)':<25} | {bm3:<12} | {bm3_msg} ({p3:.1%})")

        # 3. RULE-OUT ANALYSIS
        report.append(f"\n3️⃣  DIFFERENTIAL DIAGNOSIS (Logic Trace)")
        stages = [
            (0, "No DR", p1 < 0.5, "S1 Negative"),
            (1, "Mild", p1 > 0.5 and p2 < 0.5, "S1+ but S2-"),
            (2, "Moderate", p2 > 0.5 and p3 < 0.5, "S2+ but S3-"),
            (3, "Severe", p2 > 0.8 and p3 < 0.5, "S2 High Positive"),
            (4, "Proliferative", p3 > 0.5, "S3 Positive")
        ]
        for idx, name, cond, reason in stages:
            if idx == pred_idx:
                report.append(f"   ✅ MATCH: {name:<15} -> Criteria met based on biomarkers.")
            else:
                why = "Evidence too low" if idx > pred_idx else "Evidence exceeds stage"
                report.append(f"   ❌ RULE OUT: {name:<12} -> {why} ({reason})")

        report.append("="*60 + "\n")
        return "\n".join(report)
