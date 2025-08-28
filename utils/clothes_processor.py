#!/usr/bin/env python3
"""
Clothes Processor Utility
Cloud Run için optimize edilmiş clothes extraction
"""

import os
import sys
import cv2
import numpy as np
from PIL import Image
import torch
from ultralytics import YOLO

# Add models to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'models', 'U-2-Net'))

try:
    from model import U2NET
except ImportError:
    print("❌ U2NET model import failed")
    U2NET = None

class U2NetBackgroundRemover:
    """U2-Net background removal (optimized for Cloud Run)"""
    
    def __init__(self, model_path=None):
        if model_path is None:
            model_path = os.path.join(os.path.dirname(__file__), '..', 'models', 'saved_models', 'u2net.pth')
        
        self.model = None
        self.model_path = model_path
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"🔧 U2Net device: {self.device}")
    
    def load_model(self):
        """Load U2-Net model"""
        if self.model is None and U2NET is not None:
            print("📥 Loading U2-Net model...")
            self.model = U2NET(3, 1)
            
            if self.device.type == 'cuda':
                self.model.load_state_dict(torch.load(self.model_path))
                self.model = self.model.cuda()
            else:
                self.model.load_state_dict(torch.load(self.model_path, map_location='cpu'))
            
            self.model.eval()
            print("✅ U2-Net loaded!")
        
        return self.model
    
    def preprocess_image(self, image):
        """Preprocess image for U2-Net"""
        from torchvision import transforms
        
        if isinstance(image, str):
            image = Image.open(image).convert("RGB")
        elif isinstance(image, bytes):
            import io
            image = Image.open(io.BytesIO(image)).convert("RGB")
        
        original_size = image.size
        
        transform = transforms.Compose([
            transforms.Resize((320, 320)),
            transforms.ToTensor(),
            transforms.Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))
        ])
        
        input_tensor = transform(image)
        input_batch = input_tensor.unsqueeze(0).to(self.device)
        
        return input_batch, original_size, image
    
    def generate_mask(self, input_batch):
        """Generate mask using U2-Net"""
        with torch.no_grad():
            d1, _, _, _, _, _, _ = self.model(input_batch)
        
        pred = d1[:, 0, :, :]
        pred_max = pred.max()
        pred_min = pred.min()
        pred = (pred - pred_min) / (pred_max - pred_min)
        
        return pred.squeeze().cpu().numpy()
    
    def remove_background(self, image):
        """Remove background from image"""
        if self.model is None:
            self.load_model()
        
        if self.model is None:
            raise Exception("U2-Net model not available")
        
        input_batch, original_size, original_image = self.preprocess_image(image)
        mask_np = self.generate_mask(input_batch)
        
        # Resize mask to original size
        mask = Image.fromarray((mask_np * 255).astype(np.uint8))
        mask = mask.resize(original_size, Image.LANCZOS)
        mask_np = np.array(mask) / 255.0
        
        # Apply mask
        img_np = np.array(original_image)
        result = np.zeros((img_np.shape[0], img_np.shape[1], 4), dtype=np.uint8)
        result[:, :, :3] = img_np
        result[:, :, 3] = (mask_np * 255).astype(np.uint8)
        
        return Image.fromarray(result, 'RGBA')

class ClothesProcessor:
    """Main clothes processing class for Cloud Run"""
    
    def __init__(self):
        self.yolo_model = None
        self.bg_remover = U2NetBackgroundRemover()
        
        print("🎽 Initializing ClothesProcessor...")
        self.load_models()
    
    def load_models(self):
        """Load all models"""
        print("📥 Loading YOLO model...")
        self.yolo_model = YOLO('yolov8s.pt')
        
        print("📥 Loading U2-Net model...")
        self.bg_remover.load_model()
        
        print("✅ All models loaded!")
    
    def detect_and_extract_clothes_regions(self, image_path):
        """Detect persons and extract clothes regions"""
        results = self.yolo_model(image_path, conf=0.3)
        
        image = cv2.imread(image_path)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w = image_rgb.shape[:2]
        
        all_clothes = []
        
        for r in results:
            boxes = r.boxes
            if boxes is not None:
                for i, box in enumerate(boxes):
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    
                    if cls_id == 0:  # person
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        clothes_items = self.extract_individual_clothes(
                            image_rgb, [x1, y1, x2, y2], person_id=i
                        )
                        all_clothes.extend(clothes_items)
        
        return all_clothes, image_rgb
    
    def extract_individual_clothes(self, image_rgb, person_bbox, person_id=0):
        """Extract individual clothing items"""
        x1, y1, x2, y2 = person_bbox
        person_width = x2 - x1
        person_height = y2 - y1
        h, w = image_rgb.shape[:2]
        
        clothes_regions = {
            'shirt': {
                'bbox': [
                    max(0, x1 + int(person_width * 0.1)),
                    max(0, y1 + int(person_height * 0.15)),
                    min(w, x2 - int(person_width * 0.1)),
                    min(h, y1 + int(person_height * 0.55))
                ],
                'type': 'upper_clothing',
                'name': f'shirt_person_{person_id}'
            },
            'pants': {
                'bbox': [
                    max(0, x1 + int(person_width * 0.15)),
                    max(0, y1 + int(person_height * 0.50)),
                    min(w, x2 - int(person_width * 0.15)),
                    min(h, y2 - int(person_height * 0.05))
                ],
                'type': 'lower_clothing',
                'name': f'pants_person_{person_id}'
            },
            'shoes': {
                'bbox': [
                    max(0, x1 + int(person_width * 0.2)),
                    max(0, y2 - int(person_height * 0.15)),
                    min(w, x2 - int(person_width * 0.2)),
                    min(h, y2)
                ],
                'type': 'footwear',
                'name': f'shoes_person_{person_id}'
            },
            'jacket': {
                'bbox': [
                    max(0, x1),
                    max(0, y1 + int(person_height * 0.12)),
                    min(w, x2),
                    min(h, y1 + int(person_height * 0.65))
                ],
                'type': 'outerwear',
                'name': f'jacket_person_{person_id}'
            }
        }
        
        extracted_clothes = []
        
        for cloth_name, region_info in clothes_regions.items():
            bbox = region_info['bbox']
            x1_c, y1_c, x2_c, y2_c = bbox
            
            if x2_c <= x1_c or y2_c <= y1_c:
                continue
                
            cropped_cloth = image_rgb[y1_c:y2_c, x1_c:x2_c]
            
            if cropped_cloth.size == 0:
                continue
            
            cloth_pil = Image.fromarray(cropped_cloth)
            
            extracted_clothes.append({
                'name': region_info['name'],
                'type': region_info['type'],
                'cloth_name': cloth_name,
                'image': cloth_pil,
                'bbox': bbox,
                'person_id': person_id
            })
        
        return extracted_clothes
    
    def process_clothes_background_removal(self, clothes_items, output_dir):
        """Process background removal for all clothes"""
        os.makedirs(output_dir, exist_ok=True)
        
        processed_clothes = []
        
        for cloth_item in clothes_items:
            cloth_name = cloth_item['cloth_name']
            name = cloth_item['name']
            
            # Background removal
            cloth_no_bg = self.bg_remover.remove_background(cloth_item['image'])
            
            # Save
            filename = f"{output_dir}/{name}_{cloth_name}_no_bg.png"
            cloth_no_bg.save(filename)
            
            processed_clothes.append({
                'original_info': cloth_item,
                'processed_image': cloth_no_bg,
                'filename': filename,
                'cloth_type': cloth_item['type'],
                'cloth_name': cloth_name
            })
        
        return processed_clothes
    
    def create_clothes_showcase(self, processed_clothes, output_path):
        """Create clothes showcase"""
        if not processed_clothes:
            return None
        
        # Group by type
        clothing_groups = {
            'upper_clothing': [],
            'lower_clothing': [],
            'footwear': [],
            'outerwear': []
        }
        
        for item in processed_clothes:
            cloth_type = item['cloth_type']
            if cloth_type in clothing_groups:
                clothing_groups[cloth_type].append(item)
        
        # Create showcase
        showcase_width = 1200
        showcase_height = 800
        showcase = Image.new('RGB', (showcase_width, showcase_height), 'white')
        
        positions = {
            'upper_clothing': (50, 50, 550, 350),
            'lower_clothing': (650, 50, 1150, 350),
            'outerwear': (50, 400, 550, 700),
            'footwear': (650, 400, 1150, 700)
        }
        
        for cloth_type, items in clothing_groups.items():
            if items and cloth_type in positions:
                x1, y1, x2, y2 = positions[cloth_type]
                area_width = x2 - x1
                area_height = y2 - y1
                
                item = items[0]
                cloth_img = item['processed_image'].copy()
                
                if cloth_img.mode == 'RGBA':
                    white_bg = Image.new('RGB', cloth_img.size, 'white')
                    white_bg.paste(cloth_img, mask=cloth_img.split()[-1])
                    cloth_img = white_bg
                
                cloth_img.thumbnail((area_width-20, area_height-20), Image.LANCZOS)
                
                paste_x = x1 + (area_width - cloth_img.width) // 2
                paste_y = y1 + (area_height - cloth_img.height) // 2
                
                showcase.paste(cloth_img, (paste_x, paste_y))
        
        showcase.save(output_path)
        return output_path
    
    def extract_clothes_from_image(self, image_path, output_dir=None, create_showcase=True):
        """Main extraction method"""
        if output_dir is None:
            output_dir = 'output'
        
        # Extract clothes regions
        clothes_items, original_image = self.detect_and_extract_clothes_regions(image_path)
        
        if not clothes_items:
            return None
        
        # Process background removal
        processed_clothes = self.process_clothes_background_removal(clothes_items, output_dir)
        
        result = {
            'total_items': len(processed_clothes),
            'clothes_by_type': {},
            'all_files': [item['filename'] for item in processed_clothes]
        }
        
        # Group by type
        for item in processed_clothes:
            cloth_type = item['cloth_type']
            if cloth_type not in result['clothes_by_type']:
                result['clothes_by_type'][cloth_type] = []
            result['clothes_by_type'][cloth_type].append(item['filename'])
        
        # Create showcase
        if create_showcase:
            base_name = os.path.basename(image_path).split('.')[0]
            showcase_path = f"{output_dir}/{base_name}_clothes_showcase.png"
            result['showcase'] = self.create_clothes_showcase(processed_clothes, showcase_path)
        
        return result