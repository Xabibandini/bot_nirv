TOKEN = '8200675266:AAEP0WprvLbjUP36C5mJyjHMtDL7C1xJ8BY'
import telebot
from RGV_nirv import rgb_nirv_index, create_ndvi_colorbar
import io
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 🔐 REEMPLAZA CON TU TOKEN REAL

bot = telebot.TeleBot(TOKEN)

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    """Mensaje de bienvenida"""
    welcome_text = """
🌿 *Analizador RGB-NIRv Profesional*

📌 *Cómo usar:*
• Envíame una imagen JPG/PNG
• Procesaré toda la imagen con índice RGB-NIRv
• Aplicaré rampa de colores NDVI profesional

🎨 *Rampa de colores:*
🔵 Azul (-1): Valores bajos
🟡 Amarillo (0): Valores medios  
🟢 Verde (+1): Valores altos

⚡ *Comandos:*
/start - Este mensaje
/colorbar - Ver escala de colores
/help - Ayuda

⚠️ Solo imágenes JPG/PNG
    """
    try:
        bot.send_message(message.chat.id, welcome_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error en welcome: {e}")

@bot.message_handler(commands=['colorbar'])
def send_colorbar(message):
    """Envía la barra de colores"""
    try:
        chat_id = message.chat.id
        bot.send_message(chat_id, "🔄 Generando escala de colores NDVI...")
        colorbar = create_ndvi_colorbar()
        bot.send_photo(chat_id, colorbar, 
                      caption="🎨 Escala NDVI")
    except Exception as e:
        logger.error(f"Error en colorbar: {e}")
        bot.send_message(chat_id, "❌ Error generando la escala de colores")

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    """Maneja imágenes enviadas"""
    try:
        chat_id = message.chat.id
        logger.info(f"Imagen recibida de {chat_id}")
        
        bot.send_message(chat_id, "📥 Imagen recibida. Procesando toda la imagen...")
        
        # Obtener la foto
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        # Procesar la imagen
        processed_image = rgb_nirv_index(downloaded_file)
        
        # Enviar resultado
        bot.send_photo(chat_id, processed_image, 
                      caption="✅ Análisis RGB-NIRv completado\n🔴 -1 (bajo) -> 🔵 +1 (alto)")
        
        logger.info(f"Procesamiento exitoso para {chat_id}")
        
    except Exception as e:
        logger.error(f"Error procesando imagen: {e}")
        bot.send_message(chat_id, f"❌ Error: {str(e)}")

@bot.message_handler(content_types=['document'])
def handle_document(message):
    """Maneja documentos (imágenes)"""
    try:
        chat_id = message.chat.id
        
        if message.document.mime_type not in ['image/jpeg', 'image/png', 'image/jpg']:
            bot.send_message(chat_id, "❌ Solo acepto imágenes JPG/PNG")
            return
        
        bot.send_message(chat_id, "📥 Imagen recibida. Procesando...")
        
        # Descargar archivo
        file_info = bot.get_file(message.document.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        # Procesar
        processed_image = rgb_nirv_index(downloaded_file)
        
        # Enviar
        bot.send_document(chat_id, processed_image, 
                         caption="✅ Análisis RGB-NIRv completado\n🎨 Rampa NDVI aplicada",
                         visible_file_name="analisis_rgb_nirv_ndvi.png")
        
    except Exception as e:
        logger.error(f"Error con documento: {e}")
        bot.send_message(chat_id, f"❌ Error: {str(e)}")

@bot.message_handler(func=lambda message: True)
def handle_unknown(message):
    """Maneja mensajes desconocidos"""
    if message.text not in ['/start', '/help', '/colorbar']:
        bot.send_message(message.chat.id, 
                       "🤔 Envíame una imagen JPG/PNG para analizarla")

if __name__ == "__main__":
    print("🤖 Iniciando bot de análisis RGB-NIRv...")
    print("✅ Bot listo para recibir imágenes")

    try:
        bot.polling()
    except Exception as e:
        print(f"❌ Error al iniciar bot: {e}")