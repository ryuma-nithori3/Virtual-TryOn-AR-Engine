"""
TEXTURE SYSTEM - Virtual Try-On Realism Module
Version: 1.1 (Fixed overflow error)
Day 1: UV Mapping & Texture Loading
"""

import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional
from pathlib import Path


class TextureLoader:
    """Loads and manages garment textures"""
    
    def __init__(self, texture_dir: str = "textures"):
        self.texture_dir = Path(texture_dir)
        self.textures: Dict[str, np.ndarray] = {}
        self.texture_cache: Dict[str, np.ndarray] = {}
        
        # Create texture directory if it doesn't exist
        self.texture_dir.mkdir(exist_ok=True)
        
        print(f"✅ TextureLoader initialized")
        print(f"   Texture directory: {self.texture_dir}")
    
    def load_texture(self, texture_name: str) -> Optional[np.ndarray]:
        """
        Load a texture image from disk
        
        Args:
            texture_name: Name of texture file (e.g., "cotton_white.jpg")
        
        Returns:
            Texture as numpy array (H, W, 3) or None if not found
        """
        # Check cache first
        if texture_name in self.texture_cache:
            return self.texture_cache[texture_name]
        
        # Try to load from disk
        texture_path = self.texture_dir / texture_name
        
        if not texture_path.exists():
            # Return procedural texture as fallback
            return self._generate_procedural_texture(texture_name)
        
        # Load texture
        texture = cv2.imread(str(texture_path))
        
        if texture is None:
            print(f"❌ Failed to load texture: {texture_path}")
            return self._generate_procedural_texture(texture_name)
        
        # Convert BGR to RGB
        texture = cv2.cvtColor(texture, cv2.COLOR_BGR2RGB)
        
        # Cache it
        self.texture_cache[texture_name] = texture
        
        print(f"✅ Loaded texture: {texture_name} ({texture.shape[1]}x{texture.shape[0]})")
        return texture
    
    def _generate_procedural_texture(self, texture_name: str) -> np.ndarray:
        """
        Generate a procedural texture if file not found
        This creates fabric-like patterns algorithmically
        """
        size = 512
        
        # Parse texture type from name
        if "cotton" in texture_name.lower():
            return self._generate_cotton_texture(size)
        elif "denim" in texture_name.lower():
            return self._generate_denim_texture(size)
        elif "silk" in texture_name.lower():
            return self._generate_silk_texture(size)
        elif "knit" in texture_name.lower():
            return self._generate_knit_texture(size)
        else:
            return self._generate_checkerboard_texture(size)
    
    def _generate_checkerboard_texture(self, size: int = 512) -> np.ndarray:
        """Generate checkerboard pattern for testing"""
        texture = np.zeros((size, size, 3), dtype=np.uint8)
        square_size = 64
        
        for y in range(0, size, square_size):
            for x in range(0, size, square_size):
                if (x // square_size + y // square_size) % 2 == 0:
                    texture[y:y+square_size, x:x+square_size] = [255, 255, 255]
                else:
                    texture[y:y+square_size, x:x+square_size] = [200, 200, 200]
        
        return texture
    
    def _generate_cotton_texture(self, size: int) -> np.ndarray:
        """Generate cotton-like texture"""
        # Base color (white/beige)
        texture = np.ones((size, size, 3), dtype=np.float32) * 245
        
        # Add subtle weave pattern
        for y in range(0, size, 4):
            for x in range(0, size, 4):
                noise = np.random.randint(-10, 10)
                y_end = min(y+2, size)
                x_end = min(x+4, size)
                texture[y:y_end, x:x_end] += noise
        
        # Add overall noise
        noise = np.random.randint(-15, 15, (size, size, 3)).astype(np.float32)
        texture = texture + noise
        
        # Clip and convert to uint8
        texture = np.clip(texture, 0, 255).astype(np.uint8)
        
        # Slight blur for fabric feel
        texture = cv2.GaussianBlur(texture, (3, 3), 0)
        
        return texture
    
    def _generate_denim_texture(self, size: int) -> np.ndarray:
        """Generate denim-like texture"""
        # Base denim blue
        base_color = np.array([100, 120, 180], dtype=np.float32)
        texture = np.tile(base_color, (size, size, 1))
        
        # Add diagonal weave pattern
        for y in range(size):
            for x in range(size):
                if (x + y) % 6 < 3:
                    variation = np.random.randint(-25, 15)
                    texture[y, x] += variation
        
        # Add noise
        noise = np.random.randint(-30, 30, (size, size, 3)).astype(np.float32)
        texture = texture + noise
        
        # Clip and convert
        texture = np.clip(texture, 0, 255).astype(np.uint8)
        
        # Blur for fabric look
        texture = cv2.GaussianBlur(texture, (3, 3), 0)
        
        return texture
    
    def _generate_silk_texture(self, size: int) -> np.ndarray:
        """Generate silk-like texture (smooth, shiny)"""
        # Base color (off-white/cream)
        texture = np.ones((size, size, 3), dtype=np.float32) * 250
        
        # Add subtle shine variation
        for y in range(size):
            for x in range(size):
                # Sine wave for shine
                shine = 20 * np.sin(x * 0.1) * np.sin(y * 0.1)
                texture[y, x] += shine
        
        # Very light noise
        noise = np.random.randint(-5, 5, (size, size, 3)).astype(np.float32)
        texture = texture + noise
        
        # Clip and convert
        texture = np.clip(texture, 0, 255).astype(np.uint8)
        
        # Smooth blur
        texture = cv2.GaussianBlur(texture, (5, 5), 0)
        
        return texture
    
    def _generate_knit_texture(self, size: int) -> np.ndarray:
        """Generate knit-like texture"""
        # Base gray
        texture = np.ones((size, size, 3), dtype=np.uint8) * 200
        
        # Add knit pattern (small circles)
        for y in range(0, size, 8):
            for x in range(0, size, 8):
                offset = 4 if (y // 8) % 2 == 0 else 0
                cx = x + offset
                if cx < size - 8:
                    circle_color = (170, 170, 170)
                    cv2.circle(texture, (cx + 4, y + 4), 3, circle_color, -1)
        
        # Add noise
        noise = np.random.randint(-15, 15, (size, size, 3)).astype(np.int16)
        texture_int = texture.astype(np.int16) + noise
        texture = np.clip(texture_int, 0, 255).astype(np.uint8)
        
        # Blur
        texture = cv2.GaussianBlur(texture, (5, 5), 0)
        
        return texture
    
    def get_texture_for_garment(self, garment_name: str) -> np.ndarray:
        """
        Get appropriate texture for a garment
        Maps garment names to texture files
        """
        # Texture mapping
        texture_map = {
            "White Tank Top": "cotton_white.jpg",
            "Gray V-Neck": "cotton_gray.jpg",
            "White T-Shirt": "cotton_white.jpg",
            "Orange T-Shirt": "cotton_orange.jpg",
            "Navy Long-Sleeve": "cotton_navy.jpg",
            "White Button-Down": "cotton_white.jpg",
            "Blue Button-Down": "cotton_blue.jpg",
            "Plaid Flannel": "cotton_plaid.jpg",
            "Gray Hoodie": "knit_gray.jpg",
            "Black Hoodie": "knit_black.jpg",
            "Blue Denim Jacket": "denim_blue.jpg",
            "Black Jacket": "nylon_black.jpg",
            "Cyan Windbreaker": "nylon_cyan.jpg",
        }
        
        texture_file = texture_map.get(garment_name, "cotton_white.jpg")
        return self.load_texture(texture_file)


class UVGenerator:
    """Generates UV coordinates for physics mesh"""
    
    def __init__(self):
        self.uv_cache: Dict[tuple, np.ndarray] = {}
    
    def generate_uv_coordinates(self, mesh_width: int, mesh_height: int) -> np.ndarray:
        """
        Generate UV coordinates for a rectangular mesh grid
        
        Args:
            mesh_width: Number of vertices horizontally
            mesh_height: Number of vertices vertically
        
        Returns:
            UV coordinates array of shape (num_vertices, 2)
            Each coordinate is in range [0, 1]
        """
        # Check cache
        cache_key = (mesh_width, mesh_height)
        if cache_key in self.uv_cache:
            return self.uv_cache[cache_key]
        
        # Generate UV grid
        uv_coords = np.zeros((mesh_width * mesh_height, 2), dtype=np.float32)
        
        for y in range(mesh_height):
            for x in range(mesh_width):
                idx = y * mesh_width + x
                
                # Normalize to [0, 1] range
                u = x / (mesh_width - 1) if mesh_width > 1 else 0.5
                v = y / (mesh_height - 1) if mesh_height > 1 else 0.5
                
                uv_coords[idx] = [u, v]
        
        # Cache it
        self.uv_cache[cache_key] = uv_coords
        
        return uv_coords
    
    def get_triangle_uvs(self, triangle_indices: Tuple[int, int, int], 
                        uv_coords: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Get UV coordinates for a triangle's vertices
        
        Args:
            triangle_indices: (idx0, idx1, idx2) vertex indices
            uv_coords: Full UV coordinate array
        
        Returns:
            (uv0, uv1, uv2) UV coordinates for the three vertices
        """
        idx0, idx1, idx2 = triangle_indices
        
        uv0 = uv_coords[idx0]
        uv1 = uv_coords[idx1]
        uv2 = uv_coords[idx2]
        
        return uv0, uv1, uv2


# Test functions
def test_texture_system():
    """Test the texture loading system"""
    print("=" * 60)
    print("TEXTURE SYSTEM TEST - DAY 1")
    print("=" * 60)
    
    # Create texture loader
    loader = TextureLoader()
    
    # Test procedural textures
    print("\n📦 Testing procedural texture generation:")
    
    textures_to_test = [
        "cotton_white.jpg",
        "denim_blue.jpg",
        "silk_white.jpg",
        "knit_gray.jpg",
        "checkerboard.jpg"
    ]
    
    for texture_name in textures_to_test:
        texture = loader.load_texture(texture_name)
        if texture is not None:
            print(f"   ✅ {texture_name}: {texture.shape}")
    
    # Test UV generator
    print("\n📐 Testing UV coordinate generation:")
    uv_gen = UVGenerator()
    
    mesh_sizes = [(10, 12), (8, 10), (14, 16)]
    
    for width, height in mesh_sizes:
        uv_coords = uv_gen.generate_uv_coordinates(width, height)
        print(f"   ✅ Mesh {width}x{height}: {uv_coords.shape[0]} UV coords")
        print(f"      UV range: [{uv_coords.min():.2f}, {uv_coords.max():.2f}]")
    
    print("\n" + "=" * 60)
    print("✅ TEXTURE SYSTEM READY")
    print("=" * 60)


if __name__ == "__main__":
    test_texture_system()