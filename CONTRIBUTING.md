# Contributing Guidelines

Thank you for your interest in contributing to **Heroku Manager Bot**!

## Development Workflow
1. **Fork the Repository** to your GitHub account.
2. **Clone your fork**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/HerokuManagerBot.git
   cd HerokuManagerBot
   ```
3. **Set up Virtual Environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
4. **Create a Feature Branch**:
   ```bash
   git checkout -b feature/awesome-feature
   ```
5. **Verify Code Quality**:
   ```bash
   pyflakes plugins/ utils/ mongo/ core/ *.py
   ```
6. **Submit a Pull Request**!
