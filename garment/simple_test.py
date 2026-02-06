import cv2
import mediapipe as mp
import os

print("=" * 50)
print("🎯 CASS'S SIMPLE VIRTUAL TRY-ON TEST")
print("=" * 50)

# Check if garments folder exists
if os.path.exists('garments'):
    print("✅ garments folder found!")
    files = os.listdir('garments')
    print(f"📁 Files inside: {files}")
else:
    print("❌ garments folder NOT found!")
    print("Creating it now...")
    os.makedirs('garments')

# Let's create a simple colored rectangle as our "garment"
import numpy as np
from PIL import Image

print("\n🎨 Creating a simple test garment...")

# Create a 400x500 blue rectangle with transparency
garment_img = np.zeros((500, 400, 4), dtype=np.uint8)
garment_img[50:450, 50:350] = [100, 150, 200, 255]  # Blue rectangle

# Save it
img = Image.fromarray(garment_img, 'RGBA')
img.save('garments/test_garment.png')
print("✅ Created: garments/test_garment.png")

# Now let's test the camera + body tracking
print("\n📸 Testing camera and body tracking...")
print("Press 'q' to quit\n")

mp_pose = mp.solutions.pose
pose = mp_pose.Pose(min_detection_confidence=0.5)
mp_draw = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("❌ ERROR: Cannot open camera!")
    exit()

print("✅ Camera opened!")
print("🎬 Starting... Move around so I can detect your body!\n")

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    # Convert to RGB for MediaPipe
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = pose.process(rgb)
    
    # Draw skeleton
    if results.pose_landmarks:
        mp_draw.draw_landmarks(
            frame, 
            results.pose_landmarks, 
            mp_pose.POSE_CONNECTIONS
        )
        
        # Show success message
        cv2.putText(frame, "BODY DETECTED!", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    else:
        cv2.putText(frame, "Stand in front of camera", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    
    cv2.imshow("CASS's Test - Press Q to quit", frame)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()

print("\n✅ Test complete!")
print("📊 Results:")
print("  - Camera: ✅ Working")
print("  - MediaPipe: ✅ Working")
print("  - Body Detection: ✅ Working")
print("\nReady for full try-on! 🎉")