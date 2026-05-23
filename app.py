import os
import json
import hashlib
import hmac
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# Config from environment variables
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', '')
FB_PAGE_ACCESS_TOKEN = os.environ.get('FB_PAGE_ACCESS_TOKEN', '')
FB_APP_SECRET = os.environ.get('FB_APP_SECRET', '')
FB_VERIFY_TOKEN = os.environ.get('FB_VERIFY_TOKEN', 'betty_verify_2024')
IG_PAGE_ACCESS_TOKEN = os.environ.get('IG_PAGE_ACCESS_TOKEN', '')

message_map = {}

def send_telegram(text):
    url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage'
    payload = {'chat_id': TELEGRAM_CHAT_ID, 'text': text, 'parse_mode': 'HTML'}
    resp = requests.post(url, json=payload)
    return resp.json()

def send_fb_reply(recipient_id, text, page_token):
    url = f'https://graph.facebook.com/v19.0/me/messages'
    payload = {'recipient': {'id': recipient_id}, 'message': {'text': text}, 'messaging_type': 'RESPONSE'}
    headers = {'Authorization': f'Bearer {page_token}'}
    resp = requests.post(url, json=payload, headers=headers)
    return resp.json()

def send_ig_reply(recipient_id, text, page_token):
    url = f'https://graph.facebook.com/v19.0/me/messages'
    payload = {'recipient': {'id': recipient_id}, 'message': {'text': text}}
    headers = {'Authorization': f'Bearer {page_token}'}
    resp = requests.post(url, json=payload, headers=headers)
    return resp.json()

@app.route('/webhook', methods=['GET'])
def webhook_verify():
    mode = request.args.get('hub.mode')
    token = request.args.get('hub.verify_token')
    challenge = request.args.get('hub.challenge')
    if mode == 'subscribe' and token == FB_VERIFY_TOKEN:
        return challenge, 200
    return 'Forbidden', 403

@app.route('/webhook', methods=['POST'])
def webhook_receive():
    data = request.get_json()
    if not data:
        return 'OK', 200
    object_type = data.get('object')
    for entry in data.get('entry', []):
        page_id = entry.get('id', '')
        if object_type == 'page':
            for messaging in entry.get('messaging', []):
                sender_id = messaging.get('sender', {}).get('id')
                message = messaging.get('message', {})
                text = message.get('text', '')
                if text and sender_id != page_id:
                    tg_text = f'<b>[Facebook Messenger]</b>\nTu: {sender_id}\nNoi dung: {text}'
                    resp = send_telegram(tg_text)
                    if resp.get('result'):
                        msg_id = resp['result']['message_id']
                        message_map[msg_id] = {'platform': 'fb', 'sender_id': sender_id, 'page_token': FB_PAGE_ACCESS_TOKEN}
        elif object_type == 'instagram':
            for messaging in entry.get('messaging', []):
                sender_id = messaging.get('sender', {}).get('id')
                message = messaging.get('message', {})
                text = message.get('text', '')
                if text and sender_id != page_id:
                    tg_text = f'<b>[Instagram DM]</b>\nTu: {sender_id}\nNoi dung: {text}'
                    resp = send_telegram(tg_text)
                    if resp.get('result'):
                        msg_id = resp['result']['message_id']
                        message_map[msg_id] = {'platform': 'ig', 'sender_id': sender_id, 'page_token': IG_PAGE_ACCESS_TOKEN or FB_PAGE_ACCESS_TOKEN}
    return 'EVENT_RECEIVED', 200

@app.route('/telegram', methods=['POST'])
def telegram_receive():
    data = request.get_json()
    if not data:
        return 'OK', 200
    message = data.get('message', {})
    reply_to = message.get('reply_to_message', {})
    text = message.get('text', '')
    if reply_to and text:
        reply_to_id = reply_to.get('message_id')
        if reply_to_id in message_map:
            info = message_map[reply_to_id]
            platform = info['platform']
            sender_id = info['sender_id']
            page_token = info['page_token']
            if platform == 'fb':
                send_fb_reply(sender_id, text, page_token)
                send_telegram(f'[OK] Da gui phan hoi FB cho khach')
            elif platform == 'ig':
                send_ig_reply(sender_id, text, page_token)
                send_telegram(f'[OK] Da gui phan hoi IG cho khach')
        else:
            send_telegram('Khong tim thay cuoc hoi thoai goc. Vui long reply dung tin nhan cua khach.')
    return 'OK', 200

@app.route('/', methods=['GET'])
def index():
    return 'Betty FB/IG Telegram Bridge is running!', 200

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
