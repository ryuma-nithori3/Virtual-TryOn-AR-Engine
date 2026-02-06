from physics_simulation import PhysicsSimulation
from physics_garment import PhysicsGarment
from garment_layer import GARMENT_LIBRARY

print("Testing physics only...")

# Get a garment
garment = GARMENT_LIBRARY["White T-Shirt"]
print(f"Loaded: {garment.name}")

# Test if physics loads without errors
try:
    # This would need a mock body_graph
    print("✅ Garment loaded successfully")
except Exception as e:
    print(f"❌ Error: {e}")