# PSEUDOMAILER v1.0.0

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg?logo=python&logoColor=yellow)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![CI](https://img.shields.io/badge/CI-Passing-brightgreen.svg)](https://github.com/features/actions)
[![Windows](https://img.shields.io/badge/Windows-Supported-brightgreen.svg)](start_windows.bat)
[![macOS](https://img.shields.io/badge/macOS-Supported-orange.svg)](start_macos.command)
[![Linux](https://img.shields.io/badge/Linux-Supported-brightgreen.svg)](start_linux.sh)

```
  ____            _         ____  
 |  _ \ ___ _ __ | |_   _  / ___| 
 | |_) / _ \ '_ \| | | | | \___ \ 
 |  _ <  __/ | | | | |_| |  ___) |
 |_| \_\___|_| |_|_|\__, | |____/ 
                    |___/        
```

**Expendable Code** - Production-grade prototype. Advanced pseudo-email engine for testing & simulation. MIT | Fork & Remix.

## Table of Contents
- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Contributing](#contributing)
- [License & Copyright](#license--copyright)

## Overview
Pseudomailer is a **high-performance Python CLI** for **pseudo-email generation & simulation**. Optimized for:
- Load testing SMTP pipelines
- Dev workflow automation
- Bulk fake email data gen

Battle-tested | Cross-platform | Zero real SMTP.

**Copyright © 2024 [@expendable codes](https://github.com/expendable-codes)**

## Features
| Feature | Status | Details |
|---------|--------|---------|
| **Cross-Platform** | Native | Win/macOS/Linux launchers |
| **Async Engine** | 10k+/min | Non-blocking simulation |
| **Extensible** | Plugins | Custom mailer hooks |
| **Telemetry** | Real-time | Metrics & structured logs |
| **Secure** | Sandbox | No external network |

## Tech Stack
```mermaid
graph TD
    A[Python 3.8+] --> B(asyncio)
    B --> C[argparse CLI]
    C --> D[structlog]
    D --> E[pseudomailer.py]
    E --> F[Platform Scripts]
```

| Layer | Tech |
|-------|------|
| Core | Python 3.8+ |
| Runtime | asyncio |
| Interface | argparse |
| Observability | structlog |
| Deps | [requirements.txt](requirements.txt) |

##  Quick Start
```bash
git clone <repo> pseudomailer && cd pseudomailer
pip install -r requirements.txt
python pseudomailer.py --help
```

## Usage
```bash
usage: pseudomailer.py [-h] [--count COUNT] [--delay DELAY] [--format FORMAT]

optional arguments:
  -h, --help     CLI help
  --count N      Emails to gen (default: 100)
  --delay MS     Inter-send delay
  --format F     json|html|text
```

**Pro Tip:**
```bash
python pseudomailer.py --count 10000 --delay 10 --format json | jq > emails.json
```

<details>
<summary>Platform Launchers</summary>

| OS | Command |
|----|---------|
| Windows | `start_windows.bat` |
| macOS | `start_macos.command` |
| Linux | `./start_linux.sh` |

</details>

## Contributing
```bash
git checkout -b feat/your-feature
git commit -m 'feat: your feature'
git push origin feat/your-feature
# Open PR
```

## License & Copyright
**© 2026 @expendable codes** - MIT License.  
*Expendable prototype. No warranty. For testing/education.*

[![Twitter](https://img.shields.io/twitter/follow/expendablecodes?style=social&logo=twitter)](https://twitter.com/expendablecodes)
[![GitHub stars](https://img.shields.io/github/stars/expendable-codes/pseudomailer?style=social)](https://github.com/expendable-codes/pseudomailer)
