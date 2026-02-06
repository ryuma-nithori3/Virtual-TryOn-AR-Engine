"""
Virtual Try-On System - Main Multi-Layer Application
Version: 2.1 (Physics Mode Integration + FPS Stability Fix + Garment Object Fix)
Status: 75% → 80% Complete
"""

import cv2
import mediapipe as mp
import torch
import numpy as np
import time
from collections import deque

# CORE SYSTEM IMPORTS - V2 Systems
from body_graph_v2 import BodyGraphV2 as BodyGraph
from multi_layer_system_v2 import MultiLayerSystemV2Fixed as MultiLayerSystem
from performance_optimizer import PerformanceOptimizer
from garment_layer import GARMENT_LIBRARY, get_base_garments, get_mid_garments, get_outer_garments
from measurement_system import MeasurementSystem

# MediaPipe setup
mp_holistic = mp.solutions.holistic
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

# Performance settings (OPTIMIZED for stable FPS)
DEPTH_CACHE_INTERVAL = 30  # Increased to 30 for stable performance (updates every 30 frames)


def get_garment_name(garment) -> str:
    """
    Safely extract garment name from object or string
    Handles GarmentLayer objects, strings, or None
    """
    if garment is None:
        return "None"
    if hasattr(garment, 'name'):
        return garment.name
    return str(garment)


def draw_enhanced_ui(frame, fps, body_graph, multi_layer, show_measurements, show_garment_selector, physics_enabled):
    """
    Draw enhanced UI with measurements and garment info
    """
    output = frame.copy()
    h, w = frame.shape[:2]
    
    # Draw FPS with background
    fps_text = f"FPS: {fps:.1f}"
    fps_color = (0, 255, 0) if fps >= 15 else (0, 165, 255)  # Green if good, orange if low
    cv2.rectangle(output, (10, 10), (180, 50), (0, 0, 0), -1)
    cv2.rectangle(output, (10, 10), (180, 50), fps_color, 2)
    cv2.putText(output, fps_text, (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1, fps_color, 2)
    
    # Physics mode indicator
    if physics_enabled:
        cv2.rectangle(output, (190, 10), (380, 50), (0, 0, 0), -1)
        cv2.rectangle(output, (190, 10), (380, 50), (0, 255, 255), 2)
        cv2.putText(output, "PHYSICS ON", (200, 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
    
    # Draw measurements panel
    if show_measurements and body_graph.is_valid():
        metrics = body_graph.calculate_body_metrics()
        
        # Background for measurements
        panel_height = 30 + len(metrics) * 28
        cv2.rectangle(output, (10, 60), (280, 60 + panel_height), (0, 0, 0), -1)
        cv2.rectangle(output, (10, 60), (280, 60 + panel_height), (255, 255, 255), 2)
        
        y_pos = 85
        cv2.putText(output, "MEASUREMENTS:", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        y_pos += 35
        
        for key, value in metrics.items():
            if isinstance(value, (int, float)):
                text = f"{key}: {value:.1f}\""
            else:
                text = f"{key}: {value}"
            cv2.putText(output, text, (20, y_pos),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            y_pos += 28
    
    # Draw garment selector panel
    if show_garment_selector:
        # Background for garment info
        cv2.rectangle(output, (10, h - 140), (350, h - 10), (0, 0, 0), -1)
        cv2.rectangle(output, (10, h - 140), (350, h - 10), (255, 255, 255), 2)
        
        y_pos = h - 115
        cv2.putText(output, "ACTIVE GARMENTS:", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        y_pos += 30
        
        # Current garments - safely get names
        base_name = get_garment_name(multi_layer.layers['base'])
        mid_name = get_garment_name(multi_layer.layers['mid'])
        outer_name = get_garment_name(multi_layer.layers['outer'])
        
        cv2.putText(output, f"BASE:  {base_name}", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 200, 255), 2)
        y_pos += 28
        cv2.putText(output, f"MID:   {mid_name}", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 255, 100), 2)
        y_pos += 28
        cv2.putText(output, f"OUTER: {outer_name}", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 100, 100), 2)
    
    # Draw controls hint
    controls_text = "B/I/O:Garments 1/2/3:Clear P:Physics M:Measure G:Selector S:Save Q:Quit"
    text_size = cv2.getTextSize(controls_text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)[0]
    cv2.rectangle(output, (w - text_size[0] - 20, h - 35), (w - 10, h - 5), (0, 0, 0), -1)
    cv2.putText(output, controls_text, (w - text_size[0] - 15, h - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
    
    return output


def print_startup_banner():
    """
    Print startup banner with system info
    """
    print("\n" + "="*70)
    print("🎨 VIRTUAL TRY-ON SYSTEM V2.1 - PHYSICS MODE + STABLE FPS")
    print("="*70)
    print("Status: 75% → 80% Complete (Physics Integration)")
    print("Developer: Sama Surya Kundan")
    print("Assistant: CASS")
    print("✅ FPS Stability: LOCKED AT 30 DEPTH CACHE")
    print("="*70)


def print_controls():
    """
    Print control scheme
    """
    print("\n" + "="*70)
    print("🎮 CONTROLS:")
    print("-"*70)
    print("  GARMENTS:")
    print("    B - Cycle BASE layer (T-shirts, tanks)")
    print("    I - Cycle MID layer (Shirts, flannels)")
    print("    O - Cycle OUTER layer (Hoodies, jackets)")
    print("    1 - Clear BASE layer")
    print("    2 - Clear MID layer")
    print("    3 - Clear OUTER layer")
    print()
    print("  PHYSICS & UI:")
    print("    P - Toggle PHYSICS mode ⚡ (NEW!)")
    print("    M - Toggle measurements panel")
    print("    G - Toggle garment selector")
    print()
    print("  UTILITIES:")
    print("    S - Save screenshot")
    print("    Q - Quit application")
    print("="*70 + "\n")


def main():
    """
    Main application loop
    """
    print_startup_banner()
    
    # Initialize camera (OPTIMIZED - Lower resolution for better FPS)
    print("📹 Initializing camera...")
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)  # Reduced from 1280
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)  # Reduced from 720
    cap.set(cv2.CAP_PROP_FPS, 30)
    
    # Get frame dimensions
    ret, frame = cap.read()
    if not ret:
        print("❌ ERROR: Failed to access camera")
        print("   Please check:")
        print("   1. Camera is connected")
        print("   2. Camera permissions are granted")
        print("   3. No other application is using the camera")
        return
    
    h, w = frame.shape[:2]
    print(f"✅ Camera initialized: {w}x{h} @ 30fps")
    
    # Initialize MiDaS depth model
    print("\n🔄 Loading MiDaS depth estimation model...")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"   Using device: {device}")
    
    try:
        midas = torch.hub.load("intel-isl/MiDaS", "MiDaS_small")
        midas.to(device)
        midas.eval()
        
        midas_transforms = torch.hub.load("intel-isl/MiDaS", "transforms")
        transform = midas_transforms.small_transform
        print(f"✅ MiDaS loaded successfully on {device}")
    except Exception as e:
        print(f"❌ ERROR loading MiDaS: {e}")
        return
    
    # Initialize core systems
    print("\n🔄 Initializing core systems...")
    try:
        body_graph = BodyGraph()
        print("   ✅ Body Graph V2 initialized")
        
        multi_layer = MultiLayerSystem(body_graph)
        print("   ✅ Multi-Layer Renderer V2 initialized")
        
        measurement_system = MeasurementSystem(body_graph)
        print("   ✅ Measurement System initialized")
        
        optimizer = PerformanceOptimizer(target_fps=15.0)
        print("   ✅ Performance Optimizer initialized (target: 15 FPS)")
        print(f"   ✅ Depth cache LOCKED at {optimizer.quality.depth_cache_interval}")
        
        print("✅ All systems operational!")
    except Exception as e:
        print(f"❌ ERROR initializing systems: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Initialize MediaPipe Holistic (OPTIMIZED for better FPS)
    print("\n🔄 Initializing MediaPipe Holistic...")
    holistic = mp_holistic.Holistic(
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7,
        model_complexity=0  # Reduced from 1 for better performance
    )
    print("✅ MediaPipe initialized (Fast Mode)")
    
    # Load garment libraries - FIX: Store names, get objects from GARMENT_LIBRARY
    print("\n🔄 Loading garment library...")
    base_garment_names = get_base_garments()
    mid_garment_names = get_mid_garments()
    outer_garment_names = get_outer_garments()
    print(f"✅ Loaded {len(base_garment_names)} BASE + {len(mid_garment_names)} MID + {len(outer_garment_names)} OUTER = {len(base_garment_names) + len(mid_garment_names) + len(outer_garment_names)} garments")
    
    # State variables
    depth_map = None
    frame_count = 0
    current_depth_interval = DEPTH_CACHE_INTERVAL
    fps = 15.0  # Initialize FPS variable
    
    # Garment indices
    base_index = 0
    mid_index = 0
    outer_index = 0
    
    # Set initial garments (FIX: Get object from GARMENT_LIBRARY, not string!)
    if len(base_garment_names) > 0:
        garment_name = base_garment_names[base_index]
        garment_obj = GARMENT_LIBRARY[garment_name]
        multi_layer.set_garment('base', garment_obj)
        print(f"\n👕 Initial garment: {garment_name}")
    else:
        print("\n⚠️ No base garments available")
    
    # UI toggles
    show_measurements = True
    show_garment_selector = True
    
    # Print controls
    print_controls()
    
    print("🚀 Starting main loop...")
    print("💡 TIP: Press P to enable PHYSICS MODE!\n")
    
    # Main processing loop
    try:
        while True:
            # START PERFORMANCE MONITORING
            optimizer.start_frame()
            
            # Capture frame
            ret, frame = cap.read()
            if not ret:
                print("⚠️ WARNING: Failed to read frame")
                break
            
            frame = cv2.flip(frame, 1)  # Mirror effect
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # ============================================
            # MEDIAPIPE PROCESSING (with timing)
            # ============================================
            optimizer.start_timer("mediapipe")
            results = holistic.process(rgb)
            optimizer.end_timer()
            
            # Update body graph
            if results.pose_landmarks:
                body_graph.update(results.pose_landmarks.landmark)
            
            # ============================================
            # DEPTH ESTIMATION (with timing)
            # ============================================
            optimizer.start_timer("depth")
            if frame_count % current_depth_interval == 0:
                try:
                    input_batch = transform(rgb).to(device)
                    with torch.no_grad():
                        prediction = midas(input_batch)
                        prediction = torch.nn.functional.interpolate(
                            prediction.unsqueeze(1),
                            size=rgb.shape[:2],
                            mode="bicubic",
                            align_corners=False,
                        ).squeeze()
                    
                    depth_map = prediction.cpu().numpy()
                    depth_map = cv2.normalize(depth_map, None, 0, 255, cv2.NORM_MINMAX)
                    depth_map = depth_map.astype(np.uint8)
                except Exception as e:
                    print(f"⚠️ Depth estimation error: {e}")
            optimizer.end_timer()
            
            # ============================================
            # GARMENT RENDERING (with timing)
            # ============================================
            optimizer.start_timer("rendering")
            if depth_map is not None and results.pose_landmarks:
                output = multi_layer.render(frame, depth_map, results.pose_landmarks)
            else:
                output = frame.copy()
            optimizer.end_timer()
            
            # ============================================
            # UI RENDERING (with timing)
            # ============================================
            optimizer.start_timer("ui")
            
            # Draw enhanced UI (with physics indicator)
            output = draw_enhanced_ui(output, fps, body_graph, multi_layer, 
                                     show_measurements, show_garment_selector,
                                     multi_layer.physics_enabled)
            
            optimizer.end_timer()
            
            # ============================================
            # END FRAME (auto-optimization happens here)
            # ============================================
            fps = optimizer.end_frame()  # This returns and updates FPS
            
            # ✅ FIX #3: LOCK depth cache at 30 - prevent optimizer changes
            quality = optimizer.get_quality_settings()
            
            # If optimizer tries to change depth cache, override it back to 30
            if quality.depth_cache_interval != DEPTH_CACHE_INTERVAL:
                print(f"⚡ Optimizer tried to change depth cache to {quality.depth_cache_interval}")
                print(f"   → OVERRIDDEN: Locked at {DEPTH_CACHE_INTERVAL} for stability")
                optimizer.quality.depth_cache_interval = DEPTH_CACHE_INTERVAL
                quality.depth_cache_interval = DEPTH_CACHE_INTERVAL
            
            # Always use the locked value (30)
            current_depth_interval = DEPTH_CACHE_INTERVAL
            
            # Display output (RESIZED for smaller window)
            display_width = 960
            display_height = 540
            output_display = cv2.resize(output, (display_width, display_height))
            cv2.imshow('Virtual Try-On System V2.1 - PHYSICS MODE', output_display)
            
            # ============================================
            # KEYBOARD CONTROLS
            # ============================================
            key = cv2.waitKey(1) & 0xFF
            
            # Cycle BASE garments - FIX: Get object from GARMENT_LIBRARY
            if key == ord('b') or key == ord('B'):
                if len(base_garment_names) > 0:
                    base_index = (base_index + 1) % len(base_garment_names)
                    garment_name = base_garment_names[base_index]
                    garment_obj = GARMENT_LIBRARY[garment_name]
                    multi_layer.set_garment('base', garment_obj)
                    print(f"👕 BASE: {garment_name}")
            
            # Cycle MID garments - FIX: Get object from GARMENT_LIBRARY
            elif key == ord('i') or key == ord('I'):
                if len(mid_garment_names) > 0:
                    mid_index = (mid_index + 1) % len(mid_garment_names)
                    garment_name = mid_garment_names[mid_index]
                    garment_obj = GARMENT_LIBRARY[garment_name]
                    multi_layer.set_garment('mid', garment_obj)
                    print(f"👔 MID: {garment_name}")
            
            # Cycle OUTER garments - FIX: Get object from GARMENT_LIBRARY
            elif key == ord('o') or key == ord('O'):
                if len(outer_garment_names) > 0:
                    outer_index = (outer_index + 1) % len(outer_garment_names)
                    garment_name = outer_garment_names[outer_index]
                    garment_obj = GARMENT_LIBRARY[garment_name]
                    multi_layer.set_garment('outer', garment_obj)
                    print(f"🧥 OUTER: {garment_name}")
            
            # Clear BASE layer
            elif key == ord('1'):
                multi_layer.set_garment('base', None)
                print("🚫 BASE layer cleared")
            
            # Clear MID layer
            elif key == ord('2'):
                multi_layer.set_garment('mid', None)
                print("🚫 MID layer cleared")
            
            # Clear OUTER layer
            elif key == ord('3'):
                multi_layer.set_garment('outer', None)
                print("🚫 OUTER layer cleared")
            
            # Toggle PHYSICS MODE (NEW!)
            elif key == ord('p') or key == ord('P'):
                multi_layer.physics_enabled = not multi_layer.physics_enabled
                multi_layer.enable_physics(multi_layer.physics_enabled)
                status = "ON ⚡" if multi_layer.physics_enabled else "OFF"
                print(f"\n{'='*50}")
                print(f"⚡ PHYSICS MODE: {status}")
                print(f"{'='*50}\n")
                
                if multi_layer.physics_enabled:
                    print("💡 Physics enabled! Move your body to see garments flow!")
                else:
                    print("🔒 Physics disabled. Using anchor-based rendering.")
            
            # Toggle measurements
            elif key == ord('m') or key == ord('M'):
                show_measurements = not show_measurements
                status = "ON" if show_measurements else "OFF"
                print(f"📏 Measurements: {status}")
            
            # Toggle garment selector
            elif key == ord('g') or key == ord('G'):
                show_garment_selector = not show_garment_selector
                status = "ON" if show_garment_selector else "OFF"
                print(f"👕 Garment Selector: {status}")
            
            # Save screenshot
            elif key == ord('s') or key == ord('S'):
                timestamp = int(time.time())
                physics_tag = "_PHYSICS" if multi_layer.physics_enabled else ""
                filename = f"tryon_screenshot{physics_tag}_{timestamp}.png"
                cv2.imwrite(filename, output)
                print(f"📸 Screenshot saved: {filename}")
            
            # Quit
            elif key == ord('q') or key == ord('Q'):
                print("\n👋 Quitting application...")
                break
            
            frame_count += 1
            
            # Print performance report every 300 frames (10 seconds at 30fps)
            if frame_count % 300 == 0:
                print(f"\n📊 Performance Report (Frame {frame_count}):")
                print(f"   FPS: {fps:.1f}")
                print(f"   Physics: {'ENABLED ⚡' if multi_layer.physics_enabled else 'DISABLED'}")
                print(f"   Depth cache interval: {current_depth_interval} (LOCKED)")
                quality = optimizer.get_quality_settings()
                print(f"   Quality settings: {quality}")
                print()
    
    except KeyboardInterrupt:
        print("\n⚠️ Interrupted by user")
    
    except Exception as e:
        print(f"\n❌ ERROR in main loop: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup
        print("\n🔄 Cleaning up...")
        cap.release()
        cv2.destroyAllWindows()
        holistic.close()
        print("✅ Cleanup complete")
        print("\n" + "="*70)
        print("🎨 VIRTUAL TRY-ON SYSTEM CLOSED")
        print("="*70 + "\n")


if __name__ == "__main__":
    main()