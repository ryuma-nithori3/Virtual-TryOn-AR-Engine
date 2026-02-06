"""
QUICK FIX - Run this to test texture system
Save as: test_textures_quick.py
Run: python test_textures_quick.py
"""

import sys
import numpy as np

print("="*70)
print("🔧 VIRTUAL TRY-ON - TEXTURE SYSTEM DIAGNOSTIC")
print("="*70)
print()

# Test 1: Import all systems
print("📦 Test 1: Importing systems...")
try:
    from texture_system import TextureLoader, UVGenerator
    print("   ✅ texture_system imported")
except Exception as e:
    print(f"   ❌ texture_system import failed: {e}")
    sys.exit(1)

try:
    from garment_layer import GARMENT_LIBRARY, GarmentLayer
    print("   ✅ garment_layer imported")
except Exception as e:
    print(f"   ❌ garment_layer import failed: {e}")
    sys.exit(1)

try:
    from physics_garment import PhysicsGarment
    print("   ✅ physics_garment imported")
except Exception as e:
    print(f"   ❌ physics_garment import failed: {e}")
    sys.exit(1)

print()

# Test 2: Check garment textures
print("🎨 Test 2: Checking garment textures...")
print()

for name, garment in GARMENT_LIBRARY.items():
    print(f"📦 {name}")
    
    # Check texture attribute
    if hasattr(garment, 'texture'):
        texture = garment.texture
        if texture is not None:
            print(f"   ✅ Built-in texture: {texture.shape}, dtype={texture.dtype}")
            print(f"      Value range: [{texture.min()}, {texture.max()}]")
            
            # Check for proper RGB format
            if len(texture.shape) == 3 and texture.shape[2] == 3:
                print(f"      Format: RGB ✅")
            else:
                print(f"      Format: INVALID ❌")
        else:
            print(f"   ❌ Texture attribute is None")
    else:
        print(f"   ⚠️  No texture attribute")
    
    print()

print()

# Test 3: TextureLoader
print("🔧 Test 3: Testing TextureLoader...")
loader = TextureLoader()

test_garments = ["White T-Shirt", "Gray Hoodie", "Blue Denim Jacket"]

for name in test_garments:
    print(f"\n📦 Loading texture for: {name}")
    texture = loader.get_texture_for_garment(name)
    
    if texture is not None:
        print(f"   ✅ Loaded: {texture.shape}, dtype={texture.dtype}")
        print(f"      Range: [{texture.min()}, {texture.max()}]")
    else:
        print(f"   ❌ Failed to load")

print()

# Test 4: UV Generation
print("🔲 Test 4: Testing UV generation...")
uv_gen = UVGenerator()

test_sizes = [(10, 12), (8, 10), (14, 16)]

for w, h in test_sizes:
    uv = uv_gen.generate_uv_coordinates(w, h)
    print(f"\n   Mesh {w}x{h}:")
    print(f"   ✅ UV coords: {uv.shape}")
    print(f"      Range: U=[{uv[:, 0].min():.2f}, {uv[:, 0].max():.2f}], V=[{uv[:, 1].min():.2f}, {uv[:, 1].max():.2f}]")

print()
print("="*70)
print("✅ DIAGNOSTIC COMPLETE")
print("="*70)
print()

# Print recommendations
print("📋 FINDINGS:")
print()
print("If all textures show ✅:")
print("  → Textures are working correctly")
print("  → Issue is in the rendering pipeline")
print("  → Check multi_layer_system_v2.py line 180-250")
print()
print("If textures show ❌:")
print("  → Re-run garment_layer.py to regenerate textures")
print("  → Check texture generation in GarmentLayer.__init__")
print()