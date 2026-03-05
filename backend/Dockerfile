# משתמשים בבסיס הרשמי של Playwright - הכל כבר מותקן בפנים!
FROM mcr.microsoft.com/playwright/python:v1.40.0-jammy

WORKDIR /app

# העתקת הדרישות והתקנתן
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# העתקת הקוד של ה-Backend
COPY backend/ .

# הגדרת הפורט ל-8080 כפי שהגדרנו ב-Railway
EXPOSE 8080

# הרצת השרת
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]