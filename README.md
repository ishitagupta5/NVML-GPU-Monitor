# NVML GPU Health Monitor

A production-ready GPU hardware monitoring CLI tool using NVIDIA's Management Library (NVML) API for datacenter GPU health diagnostics.

## Overview

This tool provides real-time monitoring of GPU hardware metrics across datacenter deployments, enabling SREs and infrastructure engineers to diagnose performance issues, prevent training job failures, and maintain optimal GPU utilization in production AI workloads.

## Features

- **Real-time Hardware Metrics Tracking**
  - GPU temperature and thermal throttling detection
  - Power draw and power limit monitoring
  - Memory usage and availability
  - GPU utilization (compute and memory)
  - PCIe throughput and bandwidth
  - Clock speeds (graphics and memory)

- **Automated Alerting**
  - Thermal throttling warnings (>80°C)
  - Power limit hit detection
  - Memory exhaustion alerts (>90% usage)
  - Performance degradation tracking
  - Configurable threshold-based notifications

- **Datacenter-Ready Features**
  - JSON export for monitoring system integration
  - CSV logging for trend analysis
  - Multi-GPU support
  - Continuous monitoring mode
  - Dashboard-friendly output format

## Use Cases

### Production AI Infrastructure
- Monitor GPU clusters during distributed training workloads
- Detect hardware bottlenecks before they cause job failures
- Track thermal and power constraints in datacenter environments
- Validate GPU health after hardware deployments

### SRE Operations
- Real-time diagnostics during incident response
- Performance baseline establishment
- Capacity planning and utilization tracking
- Hardware failure prediction

## Installation

### Requirements
- Python 3.8+
- NVIDIA GPU with CUDA-capable drivers
- nvidia-ml-py3 (pynvml) library

### Setup

```bash
# Clone repository
git clone https://github.com/ishitagupta5/nvml-gpu-monitor.git
cd nvml-gpu-monitor

# Install dependencies
pip install -r requirements.txt

# Run monitor
python gpu_monitor.py
```

### Google Colab (Free GPU Access)

For testing without local GPU:

```bash
# Open in Colab
https://colab.research.google.com/github/ishitagupta5/nvml-gpu-monitor/blob/main/gpu_monitor_colab.ipynb

# Run cells to install and execute
```

## Usage

### Basic Monitoring (Single Snapshot)

```bash
python gpu_monitor.py
```

Output:
```
=== GPU Health Monitor ===
Timestamp: 2026-05-23 22:30:15

GPU 0: NVIDIA Tesla T4
  Temperature: 45°C
  Power Usage: 28W / 70W (40%)
  Memory: 3.2 GB / 15 GB (21%)
  GPU Utilization: 15%
  Memory Utilization: 8%
  Graphics Clock: 585 MHz
  Memory Clock: 5001 MHz
  PCIe Throughput: TX 0 KB/s, RX 0 KB/s
  Status: ✓ HEALTHY

=== Alerts ===
No critical issues detected.
```

### Continuous Monitoring

```bash
# Monitor every 5 seconds
python gpu_monitor.py --continuous --interval 5
```

### JSON Export (For Prometheus/Grafana Integration)

```bash
python gpu_monitor.py --json --output metrics.json
```

Output format:
```json
{
  "timestamp": "2026-05-23T22:30:15",
  "gpus": [
    {
      "id": 0,
      "name": "NVIDIA Tesla T4",
      "temperature_c": 45,
      "power_usage_w": 28,
      "power_limit_w": 70,
      "memory_used_mb": 3276,
      "memory_total_mb": 15360,
      "gpu_utilization_pct": 15,
      "memory_utilization_pct": 8,
      "alerts": []
    }
  ]
}
```

### CSV Logging (Trend Analysis)

```bash
# Log metrics every 10 seconds to CSV
python gpu_monitor.py --log metrics.csv --interval 10
```

### Custom Alert Thresholds

```bash
# Alert on temperature >75°C, memory >85%
python gpu_monitor.py --temp-threshold 75 --memory-threshold 85
```

## Architecture

```
┌─────────────────────────────────────┐
│   NVML GPU Health Monitor           │
│                                     │
│  ┌─────────────────────────────┐   │
│  │   NVML Python Bindings      │   │
│  │   (nvidia-ml-py3/pynvml)    │   │
│  └───────────┬─────────────────┘   │
│              │                      │
│  ┌───────────▼─────────────────┐   │
│  │   GPU Metrics Collector     │   │
│  │   - Temperature             │   │
│  │   - Power                   │   │
│  │   - Memory                  │   │
│  │   - Utilization             │   │
│  │   - Clock Speeds            │   │
│  └───────────┬─────────────────┘   │
│              │                      │
│  ┌───────────▼─────────────────┐   │
│  │   Alert Engine              │   │
│  │   - Threshold Checks        │   │
│  │   - Anomaly Detection       │   │
│  └───────────┬─────────────────┘   │
│              │                      │
│  ┌───────────▼─────────────────┐   │
│  │   Output Formatter          │   │
│  │   - CLI Display             │   │
│  │   - JSON Export             │   │
│  │   - CSV Logging             │   │
│  └─────────────────────────────┘   │
└─────────────────────────────────────┘
         │
         ▼
   Prometheus/Grafana
   Datacenter Monitoring
```

## Alert Types

| Alert | Trigger | Severity | Recommendation |
|-------|---------|----------|----------------|
| Thermal Throttling | Temp >80°C | CRITICAL | Check cooling system, reduce workload |
| Power Limit Hit | Power at limit | WARNING | Increase power budget or optimize code |
| Memory Exhaustion | Memory >90% | CRITICAL | Reduce batch size, check for leaks |
| Low Utilization | GPU <10% for 5min | INFO | Verify workload is running |
| PCIe Bottleneck | Sustained low throughput | WARNING | Check PCIe configuration, data pipeline |

## Integration with Production Systems

### Prometheus Metrics Export

```python
# Run as exporter on port 8000
python gpu_exporter.py --port 8000
```

Query metrics:
```
gpu_temperature_celsius{gpu="0"}
gpu_power_usage_watts{gpu="0"}
gpu_memory_used_bytes{gpu="0"}
```

### Grafana Dashboard

Import `grafana/gpu-health-dashboard.json` for pre-built visualization:
- Real-time temperature graphs
- Power consumption trends
- Memory utilization heatmaps
- Alert timeline

## Development

### Project Structure

```
nvml-gpu-monitor/
├── gpu_monitor.py          # Main CLI tool
├── gpu_collector.py        # Metrics collection logic
├── alert_engine.py         # Threshold checking and alerting
├── gpu_exporter.py         # Prometheus metrics exporter
├── requirements.txt        # Python dependencies
├── tests/
│   ├── test_collector.py   # Unit tests for collector
│   └── test_alerts.py      # Unit tests for alert engine
├── examples/
│   └── gpu_monitor_colab.ipynb  # Google Colab notebook
└── README.md
```

### Running Tests

```bash
pytest tests/
```

## Technical Details

### NVML API Coverage

This tool uses the following NVML API calls:

- `nvmlDeviceGetCount()` - Enumerate GPUs
- `nvmlDeviceGetHandleByIndex()` - Get GPU handle
- `nvmlDeviceGetName()` - Get GPU model
- `nvmlDeviceGetTemperature()` - Get temperature
- `nvmlDeviceGetPowerUsage()` - Get power draw
- `nvmlDeviceGetPowerManagementLimit()` - Get power limit
- `nvmlDeviceGetMemoryInfo()` - Get memory usage
- `nvmlDeviceGetUtilizationRates()` - Get GPU/memory utilization
- `nvmlDeviceGetClockInfo()` - Get clock speeds
- `nvmlDeviceGetPcieThroughput()` - Get PCIe bandwidth

### Performance

- Metric collection: <5ms per GPU
- Multi-GPU overhead: Linear with GPU count
- Memory footprint: <50MB
- CPU usage: <1% during continuous monitoring

## Roadmap

- [ ] Multi-node GPU cluster monitoring
- [ ] Kubernetes DaemonSet deployment
- [ ] Slack/PagerDuty alert integration
- [ ] Historical trend analysis with ML-based anomaly detection
- [ ] Support for NVIDIA MIG (Multi-Instance GPU) monitoring
- [ ] Integration with NVIDIA DCGM (Data Center GPU Manager)

## License

MIT License - see LICENSE file

## Author

**Ishita Gupta**  
Virginia Tech, Computer Science '26  
[GitHub](https://github.com/ishitagupta5) | [LinkedIn](https://linkedin.com/in/yayishita)

Built as part of datacenter infrastructure work at Robin.io, focusing on GPU cluster observability for AI/ML workloads.

## Acknowledgments

- NVIDIA for NVML API and documentation
- Robin.io internship for inspiration from production GPU monitoring needs
- Virginia Tech Computer Systems course for systems programming foundations
