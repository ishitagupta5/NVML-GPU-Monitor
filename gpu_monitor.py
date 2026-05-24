#!/usr/bin/env python3
"""
NVML GPU Health Monitor
A production-ready GPU monitoring tool for datacenter infrastructure

Author: Ishita Gupta (Virginia Tech CS '26)
Built for: Datacenter GPU health diagnostics and SRE operations
"""

import pynvml
import json
import csv
import time
import argparse
from datetime import datetime
from typing import List, Dict, Optional


class GPUMonitor:
    """Monitor GPU hardware metrics using NVIDIA Management Library (NVML)"""
    
    # Alert thresholds (configurable)
    TEMP_CRITICAL = 80  # Celsius
    TEMP_WARNING = 70
    MEMORY_CRITICAL = 90  # Percent
    MEMORY_WARNING = 80
    POWER_WARNING_RATIO = 0.95  # 95% of power limit
    
    def __init__(self):
        """Initialize NVML library"""
        try:
            pynvml.nvmlInit()
            self.device_count = pynvml.nvmlDeviceGetCount()
            print(f"✓ NVML initialized. Found {self.device_count} GPU(s)")
        except pynvml.NVMLError as e:
            print(f"✗ Failed to initialize NVML: {e}")
            print("  Make sure you have NVIDIA drivers installed and a GPU available.")
            raise
    
    def __del__(self):
        """Cleanup NVML"""
        try:
            pynvml.nvmlShutdown()
        except:
            pass
    
    def get_gpu_metrics(self, gpu_id: int) -> Dict:
        """
        Collect comprehensive metrics for a single GPU
        
        Args:
            gpu_id: GPU index (0-based)
            
        Returns:
            Dictionary containing all GPU metrics
        """
        handle = pynvml.nvmlDeviceGetHandleByIndex(gpu_id)
        
        # Basic device info
        name = pynvml.nvmlDeviceGetName(handle)
        if isinstance(name, bytes):
            name = name.decode('utf-8')
        
        # Temperature
        try:
            temperature = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
        except pynvml.NVMLError:
            temperature = None
        
        # Power
        try:
            power_usage = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # mW to W
            power_limit = pynvml.nvmlDeviceGetPowerManagementLimit(handle) / 1000.0
        except pynvml.NVMLError:
            power_usage = None
            power_limit = None
        
        # Memory
        try:
            mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
            memory_used = mem_info.used / (1024**2)  # Bytes to MB
            memory_total = mem_info.total / (1024**2)
            memory_percent = (mem_info.used / mem_info.total) * 100
        except pynvml.NVMLError:
            memory_used = None
            memory_total = None
            memory_percent = None
        
        # Utilization
        try:
            utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
            gpu_util = utilization.gpu
            memory_util = utilization.memory
        except pynvml.NVMLError:
            gpu_util = None
            memory_util = None
        
        # Clock speeds
        try:
            graphics_clock = pynvml.nvmlDeviceGetClockInfo(handle, pynvml.NVML_CLOCK_GRAPHICS)
            memory_clock = pynvml.nvmlDeviceGetClockInfo(handle, pynvml.NVML_CLOCK_MEM)
        except pynvml.NVMLError:
            graphics_clock = None
            memory_clock = None
        
        # PCIe throughput
        try:
            pcie_tx = pynvml.nvmlDeviceGetPcieThroughput(handle, pynvml.NVML_PCIE_UTIL_TX_BYTES)
            pcie_rx = pynvml.nvmlDeviceGetPcieThroughput(handle, pynvml.NVML_PCIE_UTIL_RX_BYTES)
        except pynvml.NVMLError:
            pcie_tx = None
            pcie_rx = None
        
        return {
            'id': gpu_id,
            'name': name,
            'temperature_c': temperature,
            'power_usage_w': power_usage,
            'power_limit_w': power_limit,
            'memory_used_mb': memory_used,
            'memory_total_mb': memory_total,
            'memory_percent': memory_percent,
            'gpu_utilization_pct': gpu_util,
            'memory_utilization_pct': memory_util,
            'graphics_clock_mhz': graphics_clock,
            'memory_clock_mhz': memory_clock,
            'pcie_tx_kbps': pcie_tx,
            'pcie_rx_kbps': pcie_rx
        }
    
    def check_alerts(self, metrics: Dict, temp_threshold: int = None, 
                    memory_threshold: int = None) -> List[Dict]:
        """
        Check for hardware anomalies and generate alerts
        
        Args:
            metrics: GPU metrics dictionary
            temp_threshold: Custom temperature threshold (overrides default)
            memory_threshold: Custom memory threshold (overrides default)
            
        Returns:
            List of alert dictionaries
        """
        alerts = []
        
        # Use custom thresholds if provided
        temp_crit = temp_threshold if temp_threshold else self.TEMP_CRITICAL
        mem_crit = memory_threshold if memory_threshold else self.MEMORY_CRITICAL
        
        # Thermal throttling check
        if metrics['temperature_c'] and metrics['temperature_c'] >= temp_crit:
            alerts.append({
                'severity': 'CRITICAL',
                'type': 'THERMAL_THROTTLING',
                'message': f"GPU {metrics['id']}: Temperature {metrics['temperature_c']}°C exceeds threshold {temp_crit}°C",
                'recommendation': 'Check cooling system, reduce workload, or improve airflow'
            })
        elif metrics['temperature_c'] and metrics['temperature_c'] >= self.TEMP_WARNING:
            alerts.append({
                'severity': 'WARNING',
                'type': 'HIGH_TEMPERATURE',
                'message': f"GPU {metrics['id']}: Temperature {metrics['temperature_c']}°C approaching critical",
                'recommendation': 'Monitor closely, prepare to reduce load'
            })
        
        # Memory exhaustion check
        if metrics['memory_percent'] and metrics['memory_percent'] >= mem_crit:
            alerts.append({
                'severity': 'CRITICAL',
                'type': 'MEMORY_EXHAUSTION',
                'message': f"GPU {metrics['id']}: Memory usage at {metrics['memory_percent']:.1f}%",
                'recommendation': 'Reduce batch size, check for memory leaks'
            })
        elif metrics['memory_percent'] and metrics['memory_percent'] >= self.MEMORY_WARNING:
            alerts.append({
                'severity': 'WARNING',
                'type': 'HIGH_MEMORY_USAGE',
                'message': f"GPU {metrics['id']}: Memory usage at {metrics['memory_percent']:.1f}%",
                'recommendation': 'Consider optimizing memory usage'
            })
        
        # Power limit check
        if (metrics['power_usage_w'] and metrics['power_limit_w'] and 
            metrics['power_usage_w'] / metrics['power_limit_w'] >= self.POWER_WARNING_RATIO):
            alerts.append({
                'severity': 'WARNING',
                'type': 'POWER_LIMIT_HIT',
                'message': f"GPU {metrics['id']}: Power usage {metrics['power_usage_w']:.1f}W near limit {metrics['power_limit_w']:.1f}W",
                'recommendation': 'Increase power budget or optimize workload'
            })
        
        # Low utilization (possible issue)
        if metrics['gpu_utilization_pct'] is not None and metrics['gpu_utilization_pct'] < 10:
            alerts.append({
                'severity': 'INFO',
                'type': 'LOW_UTILIZATION',
                'message': f"GPU {metrics['id']}: GPU utilization only {metrics['gpu_utilization_pct']}%",
                'recommendation': 'Verify workload is running correctly'
            })
        
        return alerts
    
    def format_cli_output(self, metrics: Dict, alerts: List[Dict]) -> str:
        """Format metrics for human-readable CLI output"""
        output = []
        
        # GPU header
        output.append(f"\nGPU {metrics['id']}: {metrics['name']}")
        
        # Temperature
        if metrics['temperature_c'] is not None:
            temp_icon = "🔥" if metrics['temperature_c'] >= self.TEMP_WARNING else "🌡️ "
            output.append(f"  {temp_icon} Temperature: {metrics['temperature_c']}°C")
        
        # Power
        if metrics['power_usage_w'] and metrics['power_limit_w']:
            power_pct = (metrics['power_usage_w'] / metrics['power_limit_w']) * 100
            output.append(f"  ⚡ Power Usage: {metrics['power_usage_w']:.1f}W / {metrics['power_limit_w']:.1f}W ({power_pct:.0f}%)")
        
        # Memory
        if metrics['memory_used_mb'] and metrics['memory_total_mb']:
            mem_gb_used = metrics['memory_used_mb'] / 1024
            mem_gb_total = metrics['memory_total_mb'] / 1024
            output.append(f"  💾 Memory: {mem_gb_used:.1f} GB / {mem_gb_total:.1f} GB ({metrics['memory_percent']:.0f}%)")
        
        # Utilization
        if metrics['gpu_utilization_pct'] is not None:
            output.append(f"  📊 GPU Utilization: {metrics['gpu_utilization_pct']}%")
        if metrics['memory_utilization_pct'] is not None:
            output.append(f"  📊 Memory Utilization: {metrics['memory_utilization_pct']}%")
        
        # Clocks
        if metrics['graphics_clock_mhz']:
            output.append(f"  🔄 Graphics Clock: {metrics['graphics_clock_mhz']} MHz")
        if metrics['memory_clock_mhz']:
            output.append(f"  🔄 Memory Clock: {metrics['memory_clock_mhz']} MHz")
        
        # PCIe
        if metrics['pcie_tx_kbps'] is not None and metrics['pcie_rx_kbps'] is not None:
            output.append(f"  🔌 PCIe Throughput: TX {metrics['pcie_tx_kbps']} KB/s, RX {metrics['pcie_rx_kbps']} KB/s")
        
        # Status
        if not alerts or all(a['severity'] == 'INFO' for a in alerts):
            output.append(f"  ✓ Status: HEALTHY")
        elif any(a['severity'] == 'CRITICAL' for a in alerts):
            output.append(f"  ✗ Status: CRITICAL")
        else:
            output.append(f"  ⚠  Status: WARNING")
        
        return "\n".join(output)
    
    def monitor_all_gpus(self, temp_threshold: int = None, memory_threshold: int = None) -> Dict:
        """
        Monitor all GPUs and return comprehensive report
        
        Returns:
            Dictionary with timestamp, metrics for all GPUs, and alerts
        """
        timestamp = datetime.now().isoformat()
        all_metrics = []
        all_alerts = []
        
        for gpu_id in range(self.device_count):
            metrics = self.get_gpu_metrics(gpu_id)
            alerts = self.check_alerts(metrics, temp_threshold, memory_threshold)
            
            metrics['alerts'] = alerts
            all_metrics.append(metrics)
            all_alerts.extend(alerts)
        
        return {
            'timestamp': timestamp,
            'gpus': all_metrics,
            'total_alerts': len(all_alerts),
            'critical_alerts': len([a for a in all_alerts if a['severity'] == 'CRITICAL'])
        }
    
    def export_json(self, report: Dict, filename: str):
        """Export metrics to JSON file"""
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"✓ Metrics exported to {filename}")
    
    def export_csv(self, report: Dict, filename: str, append: bool = False):
        """Export metrics to CSV file for trend analysis"""
        mode = 'a' if append else 'w'
        file_exists = append
        
        with open(filename, mode, newline='') as f:
            fieldnames = [
                'timestamp', 'gpu_id', 'gpu_name', 'temperature_c', 
                'power_usage_w', 'power_limit_w', 'memory_used_mb', 
                'memory_total_mb', 'memory_percent', 'gpu_utilization_pct',
                'memory_utilization_pct', 'graphics_clock_mhz', 
                'memory_clock_mhz', 'alert_count'
            ]
            
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            
            if not file_exists:
                writer.writeheader()
            
            for gpu in report['gpus']:
                row = {
                    'timestamp': report['timestamp'],
                    'gpu_id': gpu['id'],
                    'gpu_name': gpu['name'],
                    'temperature_c': gpu['temperature_c'],
                    'power_usage_w': gpu['power_usage_w'],
                    'power_limit_w': gpu['power_limit_w'],
                    'memory_used_mb': gpu['memory_used_mb'],
                    'memory_total_mb': gpu['memory_total_mb'],
                    'memory_percent': gpu['memory_percent'],
                    'gpu_utilization_pct': gpu['gpu_utilization_pct'],
                    'memory_utilization_pct': gpu['memory_utilization_pct'],
                    'graphics_clock_mhz': gpu['graphics_clock_mhz'],
                    'memory_clock_mhz': gpu['memory_clock_mhz'],
                    'alert_count': len(gpu['alerts'])
                }
                writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(
        description='NVML GPU Health Monitor - Datacenter GPU diagnostics tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Single snapshot
  python gpu_monitor.py
  
  # Continuous monitoring every 5 seconds
  python gpu_monitor.py --continuous --interval 5
  
  # Export to JSON
  python gpu_monitor.py --json --output metrics.json
  
  # Log to CSV with custom thresholds
  python gpu_monitor.py --log metrics.csv --temp-threshold 75 --memory-threshold 85
        """
    )
    
    parser.add_argument('--continuous', action='store_true',
                       help='Run continuous monitoring (Ctrl+C to stop)')
    parser.add_argument('--interval', type=int, default=5,
                       help='Monitoring interval in seconds (default: 5)')
    parser.add_argument('--json', action='store_true',
                       help='Export metrics to JSON format')
    parser.add_argument('--output', type=str,
                       help='Output filename for JSON export')
    parser.add_argument('--log', type=str,
                       help='Log metrics to CSV file')
    parser.add_argument('--temp-threshold', type=int,
                       help='Custom temperature alert threshold (°C)')
    parser.add_argument('--memory-threshold', type=int,
                       help='Custom memory alert threshold (%%)')
    
    args = parser.parse_args()
    
    # Initialize monitor
    try:
        monitor = GPUMonitor()
    except Exception as e:
        print(f"\n✗ Failed to initialize GPU monitor: {e}")
        return 1
    
    # Main monitoring loop
    try:
        iteration = 0
        while True:
            # Collect metrics
            report = monitor.monitor_all_gpus(args.temp_threshold, args.memory_threshold)
            
            # CLI output (default)
            if not args.json:
                if iteration > 0:
                    print("\n" + "="*60 + "\n")
                
                print("=== GPU Health Monitor ===")
                print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                
                for gpu in report['gpus']:
                    print(monitor.format_cli_output(gpu, gpu['alerts']))
                
                # Show alerts
                all_alerts = [a for gpu in report['gpus'] for a in gpu['alerts']]
                if all_alerts:
                    print("\n=== Alerts ===")
                    for alert in all_alerts:
                        icon = "🔴" if alert['severity'] == 'CRITICAL' else "⚠️ " if alert['severity'] == 'WARNING' else "ℹ️ "
                        print(f"{icon} [{alert['severity']}] {alert['message']}")
                        print(f"     → {alert['recommendation']}")
                else:
                    print("\n=== Alerts ===")
                    print("✓ No critical issues detected.")
            
            # JSON export
            if args.json and args.output:
                monitor.export_json(report, args.output)
            
            # CSV logging
            if args.log:
                monitor.export_csv(report, args.log, append=(iteration > 0))
                if iteration == 0:
                    print(f"✓ Logging to {args.log}")
            
            # Break if not continuous
            if not args.continuous:
                break
            
            # Wait for next iteration
            iteration += 1
            time.sleep(args.interval)
            
    except KeyboardInterrupt:
        print("\n\n✓ Monitoring stopped by user")
        return 0
    except Exception as e:
        print(f"\n✗ Error during monitoring: {e}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
