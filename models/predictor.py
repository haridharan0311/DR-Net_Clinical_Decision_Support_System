import torch
import cv2
import numpy as np
import albumentations as A
from albumentations.pytorch import ToTensorV2
from .architecture import LGMaeDRNet
from .xai_engine import DrNetRealWorldXAI

class DRSystemPredictor:
    def __init__(self, model_path="models/lgmae_drnet_final.pt"):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        # Load Architecture
        self.model = LGMaeDRNet(backbone_name="swin_base_patch4_window12_384", img_size=384)

        # Load Weights
        try:
            state = torch.load(model_path, map_location=self.device)
            # Fix DataParallel keys
            clean_state = {k.replace('module.', ''): v for k, v in state.items()}
            self.model.load_state_dict(clean_state, strict=False)
        except Exception as e:
            print(f"Error loading model: {e}")

        self.model.to(self.device).eval()
        self.xai = DrNetRealWorldXAI(self.model, self.device, img_size=384)

        self.transform = A.Compose([
            A.Resize(384, 384),
            A.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
            ToTensorV2()
        ])

    def predict(self, image_path):
        # 1. Load Image
        img_bgr = cv2.imread(image_path)
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB) # Keep clean RGB copy

        # 2. Transform
        augmented = self.transform(image=img_rgb)
        img_t = augmented['image']

        # 3. Inference
        with torch.no_grad():
            input_t = img_t.unsqueeze(0).to(self.device)
            logits, _, _, _ = self.model(input_t)
            probs = torch.softmax(logits, dim=1).cpu().numpy()[0]
            grade = int(np.argmax(probs))
            confidence = float(probs[grade])

        # Return full probability array so the caller can render a grade breakdown
        return grade, confidence, img_t, img_rgb, probs

    def generate_visuals(self, img_t, grade, original_rgb_img):
        """
        Generates XAI visuals using the high-quality RGB image.
        """
        # Visual 1
        fig1 = self.xai.visualize_lesion_graph_topology(img_t, original_rgb_img, grade)

        # Visual 2
        fig2 = self.xai.visualize_thermal_map(img_t, grade)

        # FIX: Pass original_rgb_img to Visual 3
        fig3 = self.xai.visualize_digital_angiography(img_t, original_rgb_img, grade)

        # Generate Text Report
        report_text = self.xai.generate_full_report(img_t, grade)

        return {"Visual 1": fig1, "Visual 2": fig2, "Visual 3": fig3}, report_text

