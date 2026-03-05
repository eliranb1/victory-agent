FROM python:3.12-slim

WORKDIR /app

# התקנת רק מה שחובה להרצת דפדפן, ללא פונטים ועדכוני מערכת כבדים
RUN apt-get update && apt-get install -y \
    libnss3 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    && rm -rf /var/lib/apt/lists/*

# העתקת דרישות והתקנה
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# התקנת כרום ללא תלויות נוספות כדי לחסוך זיכרון בבנייה
RUN playwright install chromium

# העתקת הקוד מתיקיית ה-backend
COPY backend/ .

EXPOSE 8080
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]