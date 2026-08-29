<p align="center">
  <img src="https://yukiapi.site/file/2XTK8ZIf" alt="Heroku Bot Banner" width="450">
</p>

<h1 align="center">⚡ 𝐇𝐄𝐑𝐎𝐊𝐔 𝐂𝐋𝐎𝐔𝐃 𝐌𝐀𝐍𝐀𝐆𝐄𝐑 𝐁𝐎𝐓 ⚡</h1>

<p align="center">
  <b>The most comprehensive, enterprise-grade multi-tenant Heroku Cloud Manager for Telegram.</b>
</p>

<p align="center">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.12-3776AB.svg?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12"></a>
  <a href="https://github.com/SUDEEPBOTS/HerokuManagerBot/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge" alt="MIT License"></a>
  <a href="https://github.com/Kurigram/Kurigram"><img src="https://img.shields.io/badge/Framework-Kurigram%20v2.2-blue.svg?style=for-the-badge" alt="Kurigram"></a>
  <a href="https://telegram.me/Herk0bot"><img src="https://img.shields.io/badge/Telegram-@Herk0bot-0088cc.svg?style=for-the-badge&logo=telegram" alt="Telegram Bot"></a>
</p>

---

## 🚀 1-Click Cloud Deployments

Deploy your own instance in less than 60 seconds using any of the cloud platform buttons below:

<p align="center">
  <a href="https://heroku.com/deploy?template=https://github.com/SUDEEPBOTS/HerokuManagerBot">
    <img src="https://www.herokucdn.com/deploy/button.svg" alt="Deploy to Heroku">
  </a>
  &nbsp;&nbsp;
  <a href="https://render.com/deploy?repo=https://github.com/SUDEEPBOTS/HerokuManagerBot">
    <img src="https://render.com/images/deploy-to-render-button.svg" alt="Deploy to Render">
  </a>
  &nbsp;&nbsp;
  <a href="https://railway.app/template?referralCode=sudeepbots">
    <img src="https://railway.app/button.svg" alt="Deploy on Railway">
  </a>
  &nbsp;&nbsp;
  <a href="https://app.koyeb.com/deploy?type=git&repository=SUDEEPBOTS/HerokuManagerBot&branch=main&name=herokumanagerbot">
    <img src="https://www.koyeb.com/static/images/deploy/button.svg" alt="Deploy to Koyeb">
  </a>
</p>

---

## ✨ Features & Capabilities

- 📱 **Paginated App Browser**: 6 apps/page with intuitive navigation and app creation.
- ⚡ **Formation & Dyno Tiers**: Turn worker/web on/off, resize dyno sizes (Eco, Basic, Standard-1X, Standard-2X).
- 📊 **Real-time Metrics**: Live graphical RAM & CPU compute load monitor with progress bars.
- 📋 **Live Logs & Dumper**: Real-time Logplex stream, crash error filter, 1000-line dark web paste, `.log` document export.
- ⚙️ **Config Vars Manager**: Inline variable editor, mask/unmask secrets, 1-click JSON backup & restore.
- 🌐 **Custom Domains & SSL**: Point DNS CNAME and manage automated SSL ACM.
- ⏪ **1-Click Rollback**: Instantly revert to any past stable deployment version.
- 👥 **Team Collaborators**: Add or remove developers by email.
- 🧹 **Build Cache Purger**: Clear corrupt pip/npm build caches with 1 tap.
- 💳 **Billing & Invoices**: Account quota calculation and monthly invoice records.
- 👑 **Super Admin Suite**: Global broadcast engine (text/photo/pin), maintenance mode, user blacklist.

---

## 🛠️ Environment Variables Configuration

| Variable | Required | Description | Example |
| :--- | :---: | :--- | :--- |
| `API_ID` | **YES** | Telegram API ID from [my.telegram.org](https://my.telegram.org) | `38674666` |
| `API_HASH` | **YES** | Telegram API Hash from [my.telegram.org](https://my.telegram.org) | `b4f0fbf8fb...` |
| `BOT_TOKEN` | **YES** | Telegram Bot Token from [@BotFather](https://t.me/BotFather) | `863034...` |
| `OWNER_ID` | **YES** | Numeric Telegram User ID of the Owner | `8622977373` |
| `MONGO_URI` | **YES** | MongoDB Atlas Connection String | `mongodb+srv://...` |
| `DB_NAME` | NO | MongoDB Database Name (Default: `HerokuManagerBot`) | `HerokuManagerBot` |
| `YUKISDB_API_KEY`| NO | YukiAPI Dark Paste Key for 1000-line Log Dumps | `ydb_live_...` |
| `START_PIC` | NO | Large Banner Picture URL for Start Message | `https://yukiapi...` |

---

## 💻 Manual VPS / Local Setup

```bash
# 1. Clone repository
git clone https://github.com/SUDEEPBOTS/HerokuManagerBot.git
cd HerokuManagerBot

# 2. Set up virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create .env configuration
cp sample.env .env
nano .env

# 5. Run the bot
python3 __main__.py
```

---

## 📄 License
This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

<p align="center">
  Made with ❤️ by <a href="https://github.com/SUDEEPBOTS"><b>SUDEEPBOTS</b></a>
</p>
