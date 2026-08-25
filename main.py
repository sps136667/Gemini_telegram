import os
import logging
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

# خواندن توکن و کلید از متغیرهای محیطی هاست
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# فعال‌سازی لاگ‌ها برای دیدن وضعیت در ترمینال
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_message = update.message.text
    print(f"\n[پیام جدید] دریافت شد از کاربر: {user_message}")
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent?key={GEMINI_API_KEY}"
    
    headers = {
        "Content-Type": "application/json"
    }
    
    payload = {
        "contents": [{
            "parts": [{"text": user_message}]
        }]
    }
    
    reply_text = ""
    
    try:
        print("در حال ارسال درخواست به سرور جمینای...")
        response = requests.post(url, headers=headers, json=payload, timeout=15)
        
        try:
            res_data = response.json()
        except Exception as json_err:
            print(f"خطا در تبدیل پاسخ به JSON: {json_err}")
            await update.message.reply_text("خطا: پاسخ دریافتی از سرور گوگل استاندارد نبود.")
            return

        if response.status_code != 200:
            print(f"خطای سرور گوگل: {res_data}")
            reply_text = f"خطای سرور گوگل (کد {response.status_code}):\n{res_data}"
        elif "error" in res_data:
            error_msg = res_data['error'].get('message', 'خطای نامشخص')
            print(f"خطای موجود در بدنه پاسخ گوگل: {error_msg}")
            reply_text = f"خطای هوش مصنوعی: {error_msg}"
        else:
            try:
                reply_text = res_data["candidates"][0]["content"]["parts"][0]["text"]
                print("پاسخ با موفقیت از جمینای دریافت شد.")
            except (KeyError, IndexError) as parse_err:
                print(f"خطا در ساختار پاسخ گوگل: {parse_err}")
                reply_text = "خطا: ساختار پاسخ گوگل تغییر کرده یا خالی است."

    except requests.exceptions.Timeout:
        print("خطا: زمان اتصال به پایان رسید.")
        reply_text = "خطا: زمان انتظار به پایان رسید."
        
    except requests.exceptions.ConnectionError as conn_err:
        print(f"خطا در اتصال شبکه: {conn_err}")
        reply_text = "خطا: ارتباط با سرورهای گوگل برقرار نشد."
        
    except Exception as e:
        print(f"خطای ناشناخته رخ داد: {e}")
        reply_text = f"یک خطای غیرمنتظره رخ داد: {str(e)}"

    await update.message.reply_text(reply_text)

if __name__ == "__main__":
    if not TELEGRAM_TOKEN or not GEMINI_API_KEY:
        print("خطا: TELEGRAM_TOKEN یا GEMINI_API_KEY تنظیم نشده‌اند!")
    
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))

    print("ربات روشن شد و آماده به کار است...")
    app.run_polling()
