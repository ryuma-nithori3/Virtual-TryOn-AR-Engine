"""
PERFORMANCE OPTIMIZER & MONITOR
By CASS 🪽

Adaptive performance system that:
- Monitors FPS and frame times
- Detects bottlenecks
- Automatically adjusts quality (DEPTH LOCKED)
- Provides optimization suggestions
- Makes system production-ready

This ensures smooth performance across different hardware.
"""

import time
import numpy as np
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class PerformanceMetrics:
    """Performance measurements for a frame"""
    total_frame_time: float
    mediapipe_time: float
    depth_time: float
    rendering_time: float
    ui_time: float
    fps: float
    frame_number: int


@dataclass
class QualitySettings:
    """Adaptive quality configuration"""
    depth_cache_interval: int  # Frames between depth updates
    landmark_smoothing: int     # Buffer size for smoothing
    mesh_complexity: int        # Triangle count (0=low, 1=med, 2=high)
    ui_complexity: int          # 0=minimal, 1=normal, 2=detailed
    texture_quality: int        # 0=low, 1=medium, 2=high


class PerformanceOptimizer:
    """
    Adaptive performance optimization system.
    
    Monitors system performance and automatically adjusts
    quality settings to maintain target FPS.
    """
    
    def __init__(self, target_fps: float = 15.0):
        self.target_fps = target_fps
        self.min_acceptable_fps = target_fps * 0.75  # 75% of target
        
        # Performance tracking
        self.metrics_buffer = deque(maxlen=30)  # Last 30 frames
        self.frame_times = {
            "total": deque(maxlen=30),
            "mediapipe": deque(maxlen=30),
            "depth": deque(maxlen=30),
            "rendering": deque(maxlen=30),
            "ui": deque(maxlen=30)
        }
        
        # Current settings (FIXED - Start with optimized depth cache)
        self.quality = QualitySettings(
            depth_cache_interval=30,  # ✅ FIX #1: Changed from 3 to 30
            landmark_smoothing=3,
            mesh_complexity=1,
            ui_complexity=1,
            texture_quality=1
        )
        
        # Optimization state
        self.frame_count = 0
        self.last_optimization_frame = 0
        self.optimization_cooldown = 30  # Frames between optimizations
        self.performance_stable = True
        
        # Bottleneck detection
        self.bottlenecks = {
            "mediapipe": 0.0,
            "depth": 0.0,
            "rendering": 0.0,
            "ui": 0.0
        }
    
    def start_frame(self):
        """Mark start of new frame"""
        self.frame_start_time = time.time()
        self.timers = {
            "mediapipe": 0.0,
            "depth": 0.0,
            "rendering": 0.0,
            "ui": 0.0
        }
        self.current_timer = None
    
    def start_timer(self, name: str):
        """Start timing a specific operation"""
        self.current_timer = name
        self.timer_start = time.time()
    
    def end_timer(self):
        """End timing current operation"""
        if self.current_timer:
            elapsed = time.time() - self.timer_start
            self.timers[self.current_timer] = elapsed
            self.current_timer = None
    
    def end_frame(self):
        """
        Mark end of frame and record metrics.
        
        Returns current FPS.
        """
        total_time = time.time() - self.frame_start_time
        fps = 1.0 / total_time if total_time > 0 else 0.0
        
        # Record metrics
        metrics = PerformanceMetrics(
            total_frame_time=total_time,
            mediapipe_time=self.timers.get("mediapipe", 0.0),
            depth_time=self.timers.get("depth", 0.0),
            rendering_time=self.timers.get("rendering", 0.0),
            ui_time=self.timers.get("ui", 0.0),
            fps=fps,
            frame_number=self.frame_count
        )
        
        self.metrics_buffer.append(metrics)
        
        # Update frame time buffers
        for key, value in self.timers.items():
            self.frame_times[key].append(value)
        self.frame_times["total"].append(total_time)
        
        self.frame_count += 1
        
        # Check if optimization needed
        if self._should_optimize():
            self._optimize_settings()
        
        return fps
    
    def _should_optimize(self) -> bool:
        """Check if we should run optimization"""
        # Need at least 10 frames of data
        if len(self.metrics_buffer) < 10:
            return False
        
        # Cooldown period
        if self.frame_count - self.last_optimization_frame < self.optimization_cooldown:
            return False
        
        # Check if performance is below target
        avg_fps = self.get_average_fps()
        if avg_fps < self.min_acceptable_fps:
            return True
        
        return False
    
    def _optimize_settings(self):
        """
        Automatically adjust quality settings to improve FPS.
        
        ✅ FIX #2: DEPTH CACHE IS LOCKED - Only optimizes rendering and UI
        """
        self.last_optimization_frame = self.frame_count
        
        # Identify primary bottleneck
        bottleneck = self._identify_bottleneck()
        
        print(f"\n⚡ Performance Optimizer Active (Frame {self.frame_count})")
        print(f"   Current FPS: {self.get_average_fps():.1f}")
        print(f"   Target FPS: {self.target_fps:.1f}")
        print(f"   Bottleneck: {bottleneck}")
        
        # Apply optimizations based on bottleneck
        optimized = False
        
        # DEPTH OPTIMIZATION DISABLED - Manual lock at 30
        if bottleneck == "depth":
            print(f"   → Depth cache LOCKED at {self.quality.depth_cache_interval} (manual override)")
            optimized = True  # Mark as handled
        
        # Rendering optimization (still active)
        elif bottleneck == "rendering":
            if self.quality.mesh_complexity > 0:
                self.quality.mesh_complexity -= 1
                optimized = True
                print(f"   → Reduced mesh complexity to {self.quality.mesh_complexity}")
        
        # UI optimization (still active)
        elif bottleneck == "ui":
            if self.quality.ui_complexity > 0:
                self.quality.ui_complexity -= 1
                optimized = True
                print(f"   → Reduced UI complexity to {self.quality.ui_complexity}")
        
        if not optimized:
            print("   → No more optimizations available")
        
        print()
    
    def _identify_bottleneck(self) -> str:
        """
        Identify which operation is taking the most time.
        
        Returns: "mediapipe", "depth", "rendering", or "ui"
        """
        # Calculate average time for each operation
        avg_times = {}
        for key, buffer in self.frame_times.items():
            if key != "total" and len(buffer) > 0:
                avg_times[key] = sum(buffer) / len(buffer)
        
        if not avg_times:
            return "unknown"
        
        # Find slowest operation
        bottleneck = max(avg_times.items(), key=lambda x: x[1])
        self.bottlenecks[bottleneck[0]] = bottleneck[1]
        
        return bottleneck[0]
    
    def get_average_fps(self) -> float:
        """Get average FPS over last 30 frames"""
        if not self.metrics_buffer:
            return 0.0
        
        fps_values = [m.fps for m in self.metrics_buffer]
        return sum(fps_values) / len(fps_values)
    
    def get_performance_summary(self) -> Dict[str, float]:
        """
        Get detailed performance breakdown.
        
        Returns average times for each operation.
        """
        summary = {
            "fps": self.get_average_fps(),
            "total_time": 0.0,
            "mediapipe_time": 0.0,
            "depth_time": 0.0,
            "rendering_time": 0.0,
            "ui_time": 0.0,
            "frame_count": self.frame_count
        }
        
        for key, buffer in self.frame_times.items():
            if len(buffer) > 0:
                summary[f"{key}_time"] = (sum(buffer) / len(buffer)) * 1000  # ms
        
        return summary
    
    def get_bottleneck_percentages(self) -> Dict[str, float]:
        """
        Get percentage of time spent in each operation.
        
        Returns: Dict of operation -> percentage
        """
        if not self.frame_times["total"] or len(self.frame_times["total"]) == 0:
            return {}
        
        avg_total = sum(self.frame_times["total"]) / len(self.frame_times["total"])
        
        percentages = {}
        for key, buffer in self.frame_times.items():
            if key != "total" and len(buffer) > 0:
                avg_time = sum(buffer) / len(buffer)
                percentages[key] = (avg_time / avg_total * 100) if avg_total > 0 else 0.0
        
        return percentages
    
    def get_quality_settings(self) -> QualitySettings:
        """Get current quality settings"""
        return self.quality
    
    def should_skip_depth_update(self, depth_counter: int) -> bool:
        """
        Check if depth update should be skipped this frame.
        
        Args:
            depth_counter: Current frame counter
        
        Returns: True if should skip
        """
        return depth_counter < self.quality.depth_cache_interval
    
    def get_status_color(self) -> tuple:
        """
        Get color for FPS display based on performance.
        
        Returns: (B, G, R) color tuple
        """
        fps = self.get_average_fps()
        
        if fps >= self.target_fps:
            return (0, 255, 0)  # Green - excellent
        elif fps >= self.min_acceptable_fps:
            return (0, 200, 255)  # Orange - acceptable
        else:
            return (0, 100, 255)  # Red - poor
    
    def get_performance_status(self) -> str:
        """Get text status of performance"""
        fps = self.get_average_fps()
        
        if fps >= self.target_fps:
            return "EXCELLENT"
        elif fps >= self.min_acceptable_fps:
            return "GOOD"
        elif fps >= self.target_fps * 0.5:
            return "ACCEPTABLE"
        else:
            return "POOR"
    
    def get_optimization_suggestions(self) -> List[str]:
        """
        Get human-readable optimization suggestions.
        
        Returns: List of suggestion strings
        """
        suggestions = []
        fps = self.get_average_fps()
        
        if fps < self.target_fps:
            bottleneck = self._identify_bottleneck()
            
            if bottleneck == "depth":
                suggestions.append("Depth cache is LOCKED at 30 for stability")
                suggestions.append("Consider GPU acceleration for MiDaS")
            
            elif bottleneck == "rendering":
                suggestions.append("Rendering is slow - reduce garment complexity")
                suggestions.append("Consider simpler textures")
            
            elif bottleneck == "mediapipe":
                suggestions.append("Body tracking is slow - already using fastest settings")
                suggestions.append("Consider GPU acceleration for MediaPipe")
            
            elif bottleneck == "ui":
                suggestions.append("UI rendering is slow - hide selector with G key")
        
        else:
            suggestions.append("Performance is excellent! No optimizations needed.")
        
        return suggestions
    
    def reset_optimization(self):
        """Reset to default quality settings (with locked depth cache)"""
        self.quality = QualitySettings(
            depth_cache_interval=30,  # ✅ Locked at 30
            landmark_smoothing=3,
            mesh_complexity=1,
            ui_complexity=1,
            texture_quality=1
        )
        print("✅ Reset to optimized quality settings (depth cache locked at 30)")


# Example usage
if __name__ == "__main__":
    print("=" * 60)
    print("PERFORMANCE OPTIMIZER & MONITOR - FIXED VERSION")
    print("=" * 60)
    
    # Create optimizer
    optimizer = PerformanceOptimizer(target_fps=15.0)
    
    print("\n✅ Performance optimizer ready!")
    print(f"   Target FPS: {optimizer.target_fps}")
    print(f"   Min acceptable: {optimizer.min_acceptable_fps}")
    print(f"   Depth cache: LOCKED at {optimizer.quality.depth_cache_interval}")
    
    print("\n🔧 Adaptive Optimizations:")
    print("   - Automatic quality adjustment")
    print("   - Bottleneck detection")
    print("   - Real-time monitoring")
    print("   - ✅ DEPTH CACHE LOCKED for stability")
    
    print("\n" + "=" * 60)
    print("✅ READY FOR INTEGRATION")
    print("=" * 60)