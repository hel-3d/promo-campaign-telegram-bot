# Telegram Promo Campaign Bot

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue.svg">
  <img src="https://img.shields.io/badge/Framework-aiogram-blue">
  <img src="https://img.shields.io/badge/Database-SQLite-lightgrey">
  <img src="https://img.shields.io/badge/AI-OpenAI%20Vision-purple">
  <img src="https://img.shields.io/badge/Status-Production-success">
</p>

<p align="center">
  <b>Production-ready Telegram bot for offline marketing campaigns</b><br>
  AI photo verification · Subscription validation · One-time promo code rewards
</p>

---

## 🚀 Overview

This project was developed for a retail marketing campaign where users enter via a QR code, interact with a Telegram bot, and receive a reward after completing several steps.

Flow:
1. User scans a QR code
2. Uploads a photo from a branded photobooth
3. Image is verified using AI (OpenAI API)
4. Subscription to a Telegram channel is checked
5. A one-time promo code is assigned and delivered

The system prevents duplicate reward issuance and stores all campaign state in a local database.

---

## 🖼 Demo

![Telegram Promo Bot Flow](https://raw.githubusercontent.com/hel-3d/hel-3d/master/projects/images/6.jpg)

Example of the bot interaction:
- invalid photo rejection (AI verification)
- successful photo validation
- subscription check
- promo code reward delivery

---

## 📖 Case Study

Detailed breakdown of the project, architecture, and implementation:
👉 https://hel-3d.github.io/hel-3d/projects/projects_telegram_promo_campaign_bot_lunar_hare.html

---

## 🧠 Key Features

- Telegram bot built with **aiogram**
- AI-based image verification (OpenAI Vision API)
- Telegram channel subscription validation
- One-time promo code distribution
- Duplicate protection (one reward per user)
- SQLite-based persistent storage
- Batch promo code import from files
- Branded reward delivery (image + code)
- Ready for deployment on external server

---

## 🏗 Architecture

```text
ostin_qr_bot/
├── app/
│   ├── bot.py            # main bot logic
│   ├── config.py         # environment config loader
│   ├── db.py             # database layer
│   ├── gpt_verify.py     # AI image verification
│   ├── keyboards.py      # Telegram UI
│   └── promo.py          # promo code logic
├── data/
│   ├── codes_10.txt      # promo codes (10%)
│   ├── codes_15.txt      # promo codes (15%)
│   ├── codes_20.txt      # promo codes (20%)
│   └── templates/
│       ├── gift_10.png   # reward image
│       ├── gift_15.png
│       └── gift_20.png
├── .env.example
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup

### 1. Clone the repository

```bash
git clone https://github.com/your-username/telegram-promo-bot.git
cd telegram-promo-bot
```

### 2. Create .env

Fill in:
```env
BOT_TOKEN=your_telegram_bot_token
OPENAI_API_KEY=your_openai_api_key
CHANNEL_USERNAME=@your_channel
DATABASE_PATH=./data/bot.db

CODES_10_PATH=./data/codes_10.txt
CODES_15_PATH=./data/codes_15.txt
CODES_20_PATH=./data/codes_20.txt
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the bot
```bash
python -m app.bot
```

---

## 🗂 Promo Codes

 * Stored as .txt (one code per line) or .xlsx
 * Separated by discount tier (10 / 15 / 20)
 * Assigned randomly
 * Marked as used immediately after assignment

---

## 🧪 Image Verification

 * The bot uses OpenAI Vision API to validate whether the uploaded image matches the expected campaign environment.
 * Accepts real photobooth images
 * Rejects unrelated photos (e.g. random selfies, screenshots)
Designed to be tolerant to partial occlusion and angles

---

## 🔐 Security Notes

 * All secrets are stored in .env
 * .env is excluded from version control
 * No API keys are stored in the codebase
 * Promo codes and database are not included in the public repo

---

## 📦 Deployment

The bot can be deployed on:
 * VPS
 * Docker container (optional)
 * cloud instance

It was originally deployed on an external server for a live campaign.

---

## 📊 Behavior

 * Each user can receive only one promo code
 * Repeat attempts return the same assigned code
 * All actions are persisted in SQLite
 * Ready for reporting and analytics

---

## 🧩 Tech Stack

 * Python
 * aiogram
 * SQLite / aiosqlite
 * OpenAI API (image verification)
 * httpx
 * dotenv
 * openpyxl

---

## 📌 Notes

This project demonstrates:
 * real-world campaign automation
 * AI-assisted validation
 * stateful reward distribution
 * fast production delivery under client constraints

---

## 📄 License

This project is for demonstration and portfolio purposes.

---
