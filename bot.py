import requests
import hashlib
import time
import random
import os
from datetime import datetime

# ================== CONFIGURAÇÕES ==================
TOKEN = "8963077145:AAF_oMlk4chyIQbst_3CH7u1pwttWG1Y7o0"
CHANNEL_ID = "@achadinhosshopeepremiumac"

AFFILIATE_APP_ID = "18379321188"
AFFILIATE_SECRET = "5AAVSPZUUFFDNHC3LNUMQ2D4R5FEQESW"

KEYWORDS = ["fone bluetooth", "carregador", "powerbank", "mouse sem fio", "teclado", "suporte celular", "ventilador"]

MAX_PRICE = 250
MIN_DISCOUNT = 25
MIN_RATING = 4.5

ARQUIVO_PUBLICADOS = "publicados_hoje.txt"
# ===================================================

def carregar_publicados():
    if os.path.exists(ARQUIVO_PUBLICADOS):
        with open(ARQUIVO_PUBLICADOS, "r", encoding="utf-8") as f:
            return {line.strip() for line in f if line.strip()}
    return set()

def salvar_publicado(item_id):
    with open(ARQUIVO_PUBLICADOS, "a", encoding="utf-8") as f:
        f.write(f"{item_id}\n")

def generate_affiliate_link(shop_id, item_id):
    base_url = "https://affiliate.shopee.com.br/api/v3/product/link"
    timestamp = int(time.time())
    sign_str = f"{AFFILIATE_APP_ID}{timestamp}{AFFILIATE_SECRET}"
    sign = hashlib.sha256(sign_str.encode()).hexdigest()
    
    payload = {
        "app_id": AFFILIATE_APP_ID,
        "timestamp": timestamp,
        "sign": sign,
        "shop_id": shop_id,
        "item_id": item_id,
        "sub_id": "canal"
    }
    
    try:
        r = requests.post(base_url, json=payload, timeout=10)
        return r.json().get("data", {}).get("short_link") or f"https://shopee.com.br/product/{shop_id}/{item_id}"
    except:
        return f"https://shopee.com.br/product/{shop_id}/{item_id}"

def buscar_ofertas(keyword):
    url = "https://shopee.com.br/api/v4/search/search_items"
    params = {"keyword": keyword, "limit": 40, "by": "sales", "order": "desc", "page_type": "search"}
    headers = {"User-Agent": "Mozilla/5.0"}
    
    try:
        resp = requests.get(url, params=params, headers=headers)
        items = resp.json().get("items", [])
    except:
        return []
    
    ofertas = []
    for item in items:
        prod = item.get("item_basic", {})
        if not prod: continue
            
        price = prod.get("price", 0) / 100000
        price_before = prod.get("price_before_discount", price) / 100000
        discount = int((prod.get("discount") or "0").replace("%", "") or 0)
        rating = prod.get("item_rating", {}).get("rating_star", 0)
        
        if price > MAX_PRICE or discount < MIN_DISCOUNT or rating < MIN_RATING:
            continue
            
        ofertas.append({
            "item_id": prod["itemid"],
            "nome": prod["name"][:90],
            "preco": f"R$ {price:.2f}",
            "preco_antigo": f"R$ {price_before:.2f}" if price_before > price + 1 else None,
            "desconto": f"{discount}%",
            "rating": rating,
            "link": generate_affiliate_link(prod["shopid"], prod["itemid"]),
            "imagem": f"https://cf.shopee.com.br/file/{prod['image']}_tn",
            "vendidos": prod.get("historical_sold", 0)
        })
    
    ofertas.sort(key=lambda x: int(x["desconto"].replace("%", "")), reverse=True)
    return ofertas[:4]

def postar_no_canal(oferta):
    caption = f"🔥 **{oferta['nome']}**\n\n💰 {oferta['preco']} "
    if oferta['preco_antigo']:
        caption += f"~~{oferta['preco_antigo']}~~ "
    caption += f"**{oferta['desconto']} OFF**\n⭐ {oferta['rating']:.1f} • 📦 +{oferta['vendidos']} vendidos\n\n👉 [COMPRAR AGORA]({oferta['link']})"
    
    url = f"https://api.telegram.org/bot{TOKEN}/sendPhoto"
    data = {"chat_id": CHANNEL_ID, "caption": caption, "parse_mode": "Markdown"}
    try:
        photo = requests.get(oferta['imagem']).content
        requests.post(url, data=data, files={"photo": photo})
    except:
        pass

# ================== EXECUÇÃO ==================
def main():
    print(f"Iniciando - {datetime.now()}")
    publicados = carregar_publicados()
    
    for keyword in KEYWORDS:
        ofertas = buscar_ofertas(keyword)
        for oferta in ofertas:
            if str(oferta["item_id"]) in publicados:
                continue
            postar_no_canal(oferta)
            salvar_publicado(oferta["item_id"])
            publicados.add(str(oferta["item_id"]))
            time.sleep(random.uniform(8, 18))
        time.sleep(5)

if __name__ == "__main__":
    while True:
        main()
        time.sleep(4 * 60 * 60)  # 4 horas
