from flask import Flask, request, json
import vk_api
import os

# ========== НАСТРОЙКИ ==========
VK_TOKEN = "vk1.a.CBFAv08yJW8Gn8L1hbfcCYPhqTG0b_OHC1PV4ZmfMf-5wGMSZs8s54IsDHsNdofmTLPU6jnlKtvd71eJ6_JYGwL8GlhM1PTlnP4SkfryobxTzVCJ2o2ThQy2nZH6i-c96Me4rt3EmJMVXJasgAlyR32GVstfe8OP4Fy0u64E0I6iRDMH6mgw0oIC6B7apobsBlr-LwdACMXK2UpihRrrkw"
CONFIRMATION_TOKEN = "49e03ba7"  # Получите в настройках Callback API группы
SECRET_KEY = ""  # (опционально) для безопасности

# Загружаем настройки автопостинга из JSON
AUTOPOST_FILE = os.path.join("data", "autopost.json")

def load_autopost_chats():
    """Загрузка списка чатов для автопостинга"""
    if not os.path.exists(AUTOPOST_FILE):
        return []
    try:
        with open(AUTOPOST_FILE, 'r', encoding='utf-8') as f:
            settings = json.load(f)
            # Возвращаем только включенные чаты
            return [int(peer_id) for peer_id, data in settings.items() if data.get("enabled", False)]
    except:
        return []

# ========== ИНИЦИАЛИЗАЦИЯ ==========
app = Flask(__name__)
vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()

print("🌐 Callback API сервер запущен!")
print(f"📢 Автопостинг в чаты: {load_autopost_chats()}")

@app.route('/', methods=['POST'])
def callback():
    """Обработка событий от VK Callback API"""
    try:
        data = json.loads(request.data)
        
        # Подтверждение сервера
        if data['type'] == 'confirmation':
            print("[CALLBACK] Запрос на подтверждение сервера")
            return CONFIRMATION_TOKEN
        
        # Проверка секретного ключа (если установлен)
        if SECRET_KEY and data.get('secret') != SECRET_KEY:
            print("[CALLBACK] Неверный секретный ключ!")
            return 'error'
        
        # Новый пост на стене
        if data['type'] == 'wall_post_new':
            post = data['object']
            post_id = post['id']
            owner_id = post['owner_id']
            
            print(f"[CALLBACK] Новый пост: wall{owner_id}_{post_id}")
            
            # Загружаем актуальный список чатов
            autopost_chats = load_autopost_chats()
            
            if not autopost_chats:
                print("[CALLBACK] Нет активных чатов для автопостинга")
                return 'ok'
            
            # Отправляем репост во все чаты
            for peer_id in autopost_chats:
                try:
                    wall_attachment = f"wall{owner_id}_{post_id}"
                    
                    vk.messages.send(
                        peer_id=peer_id,
                        message="📢 Новый пост в группе!",
                        attachment=wall_attachment,
                        random_id=0
                    )
                    
                    print(f"[CALLBACK] ✅ Репост отправлен в чат {peer_id}")
                    
                except Exception as e:
                    print(f"[CALLBACK] ❌ Ошибка отправки в {peer_id}: {e}")
        
        return 'ok'
        
    except Exception as e:
        print(f"[CALLBACK] Ошибка обработки: {e}")
        return 'error'

if __name__ == '__main__':
    # Получаем порт из переменной окружения (для Render.com)
    # Локально будет использоваться 5000
    port = int(os.environ.get('PORT', 5000))
    
    print(f"🚀 Сервер запускается на порту {port}")
    
    # Для продакшена используйте gunicorn через команду:
    # gunicorn -w 2 -b 0.0.0.0:$PORT callback_server:app
    app.run(host='0.0.0.0', port=port, debug=False)
