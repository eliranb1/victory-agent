# 🛒 סוכן קניות ויקטורי

סוכן AI חכם שמקבל רשימת קניות (טקסט / כתב יד / קול / קובץ) ואוסף את כל המוצרים בויקטורי אונליין אוטומטית.

---

## 🚀 פריסה ל-Railway (5 דקות)

### שלב 1 – העלאה ל-GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USER/victory-agent.git
git push -u origin main
```

### שלב 2 – יצירת פרויקט ב-Railway

1. היכנס ל-[railway.app](https://railway.app) והתחבר עם GitHub
2. לחץ **New Project** → **Deploy from GitHub repo**
3. בחר את ה-repo שיצרת

### שלב 3 – הוסף שני Services

Railway יזהה את `docker-compose.yml` אוטומטית ויצור שני services:
- `backend` – שרת Python + Playwright
- `frontend` – Nginx + PWA

### שלב 4 – הגדרת משתני סביבה

ב-**backend service** → לשונית **Variables** → הוסף:

| שם משתנה | ערך |
|---|---|
| `ANTHROPIC_API_KEY` | המפתח שלך מ-console.anthropic.com |
| `OPENAI_API_KEY` | המפתח שלך (לקול – אופציונלי) |
| `VICTORY_USERNAME` | האימייל שלך בויקטורי |
| `VICTORY_PASSWORD` | הסיסמה שלך בויקטורי |

### שלב 5 – קבלת הדומיין

ב-**frontend service** → לשונית **Settings** → **Generate Domain**

תקבל לינק כמו: `https://victory-agent-production.up.railway.app`

### שלב 6 – התקנה כ-PWA בנייד

1. פתח את הלינק בנייד (Safari/Chrome)
2. לחץ על **"הוסף למסך הבית"**
3. האפליקציה מותקנת! 🎉

---

## 📱 שיטות הזנת רשימה

| שיטה | תיאור |
|---|---|
| ⌨️ טקסט | הקלד כל פריט בשורה נפרדת |
| 📷 צילום | צלם פתק / לוח מקרר / כתב יד |
| 🖼️ גלריה | בחר תמונה קיימת מהגלריה |
| 🎤 קול | הקלט את הרשימה בעברית |
| 📄 קובץ | TXT, PDF, Excel, Word |

---

## 🔄 קבלת קובץ מוואטסאפ

1. בוואטסאפ – לחץ **שתף** על הקובץ / תמונה
2. בחר **"סוכן קניות"** מרשימת האפליקציות
3. הסוכן נפתח עם הרשימה אוטומטית!

---

## 🏗️ ארכיטקטורה

```
PWA (React-like vanilla JS)
    ↕ REST API
FastAPI + Claude Vision
    ↕
Playwright → victoryonline.co.il
```

---

## 📁 מבנה הפרויקט

```
victory-agent/
├── backend/
│   ├── main.py          # FastAPI – נקודות קצה
│   ├── agent.py         # Playwright – גלישה בויקטורי
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── public/
│   │   ├── index.html   # PWA – ממשק מלא
│   │   ├── manifest.json
│   │   └── sw.js        # Service Worker
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```
