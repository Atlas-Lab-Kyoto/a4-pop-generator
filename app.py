import html
import math
import os
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="A4タテ POP自動生成ツール", layout="wide")


# --- Gemini 構造化出力スキーマ ---
class PopContent(BaseModel):
    badge: str = Field(
        description="POP上部の短いラベル（6文字以内。例：季節限定、スタッフ推、定番人気、新入荷）"
    )
    catchcopy: str = Field(
        description="目を引く主見出し（18文字以内。体言止めや自然な語り口で、大げさな表現は避ける）"
    )
    subcopy: str = Field(
        description="主見出しを補う短い一文（28文字以内）"
    )
    description: str = Field(
        description="商品の魅力・製法・味わいを伝える自然な紹介文（90〜130文字程度。改行を1〜2回入れて読みやすくする）"
    )
    serving_tip: str = Field(
        description="おすすめの食べ方・使い方（45文字以内）"
    )
    recommended_theme: Literal["classic", "seasonal", "craft", "warm"] = Field(
        description=(
            "商品の雰囲気に最も合うデザインテーマ。"
            "classic=定番・信頼感（深緑×生成り）、"
            "seasonal=旬・フレッシュ（茜色×白）、"
            "craft=生産者・職人こだわり（濃紺×和紙風）、"
            "warm=お惣菜・おやつ・温かみ（焦げ茶×クリーム）"
        )
    )


# --- デザインテーマ定義 ---
THEMES = {
    "classic": {
        "label": "定番・信頼感（深緑 × 生成り）",
        "bg": "#FAF9F5",
        "border": "#2D4A3E",
        "accent": "#2D4A3E",
        "accent_light": "#E8EFEA",
        "text": "#222222",
        "subtext": "#555555",
        "price_color": "#1E352B",
    },
    "seasonal": {
        "label": "季節のおすすめ・旬（茜色 × 白）",
        "bg": "#FFFFFF",
        "border": "#B84A39",
        "accent": "#B84A39",
        "accent_light": "#FBECE9",
        "text": "#222222",
        "subtext": "#555555",
        "price_color": "#A33827",
    },
    "craft": {
        "label": "生産者・こだわり（濃紺 × 白）",
        "bg": "#F8F9FB",
        "border": "#263859",
        "accent": "#263859",
        "accent_light": "#E9EDF5",
        "text": "#1D2430",
        "subtext": "#4E5869",
        "price_color": "#1B2A4A",
    },
    "warm": {
        "label": "惣菜・おやつ・温かみ（焦げ茶 × クリーム）",
        "bg": "#FDF8F0",
        "border": "#7A4B2A",
        "accent": "#7A4B2A",
        "accent_light": "#F4E8D8",
        "text": "#2B2118",
        "subtext": "#5C4B3B",
        "price_color": "#693D1E",
    },
}


def get_server_api_key() -> str:
    """サーバー側の Secrets または環境変数からAPIキーを取得する"""
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()


def generate_pop_with_gemini(
    api_key: str,
    product_name: str,
    features: str,
    origin_or_maker: str,
) -> PopContent:
    client = genai.Client(api_key=api_key)

    system_instruction = """
あなたは地域密着型のこだわりスーパーマーケットの熟練売場担当者です。
入力された商品情報をもとに、A4縦型POPの文章構成と最適なデザインテーマを作成してください。

【文章作成のルール】
- お客様にそっと語りかけるような、誠実で温かみのある自然な日本語にすること。
- 誇大表現や安売りチラシのような煽り文句（「至福のひととき」「ワンランク上の」「絶対買い！」「ぜひお試しください」など）は使わないこと。
- 素材の良さ、作り方、食卓での具体的なシーンが目に浮かぶ表現を優先すること。
- 文字数制限を厳守し、A4用紙に印刷した際に余白が美しく保たれるボリュームにすること。
"""

    prompt = f"""
以下の商品のPOP文案とデザインテーマを作成してください。

- 商品名: {product_name}
- 産地・メーカー名: {origin_or_maker if origin_or_maker else "指定なし"}
- 商品の特徴・メモ:
{features}
"""

    response = client.models.generate_content(
        model="gemini-3-flash-preview",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=PopContent,
            temperature=0.7,
        ),
    )
    return response.parsed


def build_a4_html(
    theme_key: str,
    badge: str,
    catchcopy: str,
    subcopy: str,
    product_name: str,
    origin_or_maker: str,
    description: str,
    serving_tip: str,
    base_price: int,
    tax_rate: int,
    unit_label: str,
) -> str:
    t = THEMES[theme_key]
    tax_included = math.floor(base_price * (1 + tax_rate / 100))

    e_badge = html.escape(badge)
    e_catch = html.escape(catchcopy)
    e_sub = html.escape(subcopy)
    e_name = html.escape(product_name)
    e_origin = html.escape(origin_or_maker)
    e_desc = html.escape(description).replace("\n", "<br>")
    e_tip = html.escape(serving_tip)
    e_unit = html.escape(unit_label)

    catch_size = "32px" if len(catchcopy) <= 13 else "26px"
    name_size = "25px" if len(product_name) <= 18 else "20px"

    origin_block = f'<div class="origin">{e_origin}</div>' if e_origin else ""

    return f"""
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700&family=Noto+Serif+JP:wght@600;700&display=swap');

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  body {{
    background-color: #E5E7EB;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 14px;
    font-family: 'Noto Sans JP', sans-serif;
  }}

  .toolbar {{
    width: 100%;
    max-width: 560px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 12px;
    background: #ffffff;
    padding: 10px 14px;
    border-radius: 8px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.08);
  }}

  .toolbar span {{
    font-size: 12px;
    color: #4B5563;
  }}

  .print-btn {{
    background-color: {t["accent"]};
    color: #ffffff;
    border: none;
    padding: 9px 18px;
    font-size: 13px;
    font-weight: 700;
    border-radius: 6px;
    cursor: pointer;
    white-space: nowrap;
  }}

  .print-btn:hover {{
    opacity: 0.9;
  }}

  /* 画面プレビュー用（枠内に収まるよう調整） */
  .a4-sheet {{
    width: 100%;
    max-width: 560px;
    min-height: 790px;
    background-color: {t["bg"]};
    padding: 18px;
    box-shadow: 0 10px 25px rgba(0,0,0,0.15);
    display: flex;
    flex-direction: column;
  }}

  .outer-frame {{
    width: 100%;
    flex: 1;
    border: 3px solid {t["border"]};
    padding: 5px;
    display: flex;
    flex-direction: column;
  }}

  .inner-frame {{
    width: 100%;
    flex: 1;
    border: 1px solid {t["border"]};
    padding: 22px 20px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  .top-section {{
    text-align: center;
  }}

  .badge {{
    display: inline-block;
    background-color: {t["accent"]};
    color: #FFFFFF;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.12em;
    padding: 5px 18px;
    border-radius: 999px;
    margin-bottom: 14px;
  }}

  .catchcopy {{
    font-family: 'Noto Serif JP', serif;
    font-size: {catch_size};
    font-weight: 700;
    color: {t["accent"]};
    line-height: 1.4;
    letter-spacing: 0.03em;
    margin-bottom: 10px;
    overflow-wrap: anywhere;
  }}

  .subcopy {{
    font-size: 14px;
    font-weight: 500;
    color: {t["subtext"]};
    line-height: 1.6;
  }}

  .divider {{
    width: 54px;
    height: 2px;
    background-color: {t["accent"]};
    margin: 14px auto;
  }}

  .middle-section {{
    flex-grow: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
  }}

  .product-header {{
    text-align: center;
    margin-bottom: 14px;
  }}

  .origin {{
    font-size: 12px;
    font-weight: 700;
    color: {t["accent"]};
    letter-spacing: 0.08em;
    margin-bottom: 4px;
  }}

  .product-name {{
    font-size: {name_size};
    font-weight: 700;
    color: {t["text"]};
    line-height: 1.35;
  }}

  .description-box {{
    font-size: 15.5px;
    line-height: 1.85;
    color: {t["text"]};
    text-align: left;
    padding: 0 6px;
    margin-bottom: 16px;
  }}

  .tip-box {{
    background-color: {t["accent_light"]};
    border-left: 4px solid {t["accent"]};
    padding: 12px 14px;
    border-radius: 4px;
  }}

  .tip-title {{
    font-size: 12px;
    font-weight: 700;
    color: {t["accent"]};
    margin-bottom: 4px;
  }}

  .tip-text {{
    font-size: 14px;
    font-weight: 500;
    color: {t["text"]};
    line-height: 1.5;
  }}

  .bottom-section {{
    border-top: 2px dashed {t["border"]};
    padding-top: 12px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
  }}

  .unit-info {{
    font-size: 14px;
    font-weight: 700;
    color: {t["subtext"]};
    padding-bottom: 4px;
  }}

  .price-block {{
    text-align: right;
  }}

  .base-price-row {{
    display: flex;
    align-items: baseline;
    justify-content: flex-end;
    color: {t["price_color"]};
  }}

  .price-label {{
    font-size: 13px;
    font-weight: 700;
    margin-right: 6px;
  }}

  .price-number {{
    font-size: 46px;
    font-weight: 700;
    line-height: 1;
    letter-spacing: -0.02em;
  }}

  .price-yen {{
    font-size: 18px;
    font-weight: 700;
    margin-left: 3px;
  }}

  .tax-row {{
    font-size: 13px;
    font-weight: 500;
    color: {t["subtext"]};
    margin-top: 4px;
  }}

  /* A4タテ印刷時専用スタイル (210mm x 297mm) */
  @page {{
    size: A4 portrait;
    margin: 0;
  }}

  @media print {{
    body {{
      background: none;
      padding: 0;
    }}
    .toolbar {{
      display: none !important;
    }}
    .a4-sheet {{
      box-shadow: none;
      margin: 0;
      width: 210mm;
      max-width: 210mm;
      height: 297mm;
      min-height: 297mm;
      padding: 14mm;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}
    .outer-frame {{
      padding: 4mm;
    }}
    .inner-frame {{
      padding: 12mm 12mm 10mm 12mm;
    }}
  }}
</style>
</head>
<body>

  <div class="toolbar">
    <span>※ 印刷時は「倍率：100%」「余白：なし」を選択してください</span>
    <button class="print-btn" onclick="window.print()">🖨️ A4タテで印刷 / PDF保存</button>
  </div>

  <div class="a4-sheet">
    <div class="outer-frame">
      <div class="inner-frame">
        <div class="top-section">
          <div class="badge">{e_badge}</div>
          <div class="catchcopy">{e_catch}</div>
          <div class="subcopy">{e_sub}</div>
          <div class="divider"></div>
        </div>

        <div class="middle-section">
          <div class="product-header">
            {origin_block}
            <div class="product-name">{e_name}</div>
          </div>

          <div class="description-box">
            {e_desc}
          </div>

          <div class="tip-box">
            <div class="tip-title">おすすめの楽しみ方</div>
            <div class="tip-text">{e_tip}</div>
          </div>
        </div>

        <div class="bottom-section">
          <div class="unit-info">{e_unit}</div>
          <div class="price-block">
            <div class="base-price-row">
              <span class="price-label">本体価格</span>
              <span class="price-number">{base_price:,}</span>
              <span class="price-yen">円</span>
            </div>
            <div class="tax-row">
              （税込 {tax_included:,}円 ／ 税率{tax_rate}%）
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>

</body>
</html>
"""


# --- UI構築 ---
st.title("📄 A4タテ POP自動生成アプリ")

if "pop_data" not in st.session_state:
    st.session_state.pop_data = {
        "badge": "スタッフ推",
        "catchcopy": "素材本来の甘みが広がる、やさしい味わい",
        "subcopy": "毎日の食卓にそっと寄り添う定番の一品",
        "description": "余計な添加物を使わず、素材が持つ本来の香りとコクを丁寧に引き出しました。\nひと口食べると、穏やかな旨みがじんわりと広がります。",
        "serving_tip": "まずはそのまま、温めたバゲットや季節の野菜と合わせて。",
        "theme": "classic",
    }

col_input, col_preview = st.columns([1, 1.35], gap="large")

with col_input:
    st.subheader("1. 商品情報の入力")
    with st.form("input_form"):
        product_name = st.text_input(
            "商品名（必須）",
            value="京都・美山平飼い卵の濃厚プリン",
        )
        origin_or_maker = st.text_input(
            "産地・メーカー名（任意）",
            value="京都府南丹市美山町",
        )
        features = st.text_area(
            "商品の特徴・メモ（箇条書きや話し言葉でOK）",
            value="・美山の平飼い卵と牛乳を使用\n・香料や保存料は不使用\n・固すぎずとろけすぎない絶妙な食感\n・ほろ苦いカラメルが大人にも人気",
            height=120,
        )

        p_col1, p_col2, p_col3 = st.columns([1.2, 1, 1])
        with p_col1:
            base_price = st.number_input(
                "本体価格（税抜・円）",
                min_value=1,
                max_value=999999,
                value=380,
                step=10,
            )
        with p_col2:
            tax_rate = st.selectbox("消費税率", options=[8, 10], index=0)
        with p_col3:
            unit_label = st.text_input("内容量・単位", value="1個（110g）")

        submitted = st.form_submit_button(
            "✨ AIでコピーとデザインを自動生成",
            use_container_width=True,
            type="primary",
        )

    if submitted:
        api_key = get_server_api_key()
        if not api_key:
            st.error("サーバー側に GEMINI_API_KEY が設定されていません。Secrets または環境変数を確認してください。")
        elif not product_name.strip():
            st.error("商品名を入力してください。")
        else:
            with st.spinner("Geminiがキャッチコピーとデザイン構成を考えています..."):
                try:
                    result = generate_pop_with_gemini(
                        api_key=api_key,
                        product_name=product_name,
                        features=features,
                        origin_or_maker=origin_or_maker,
                    )
                    st.session_state.pop_data = {
                        "badge": result.badge,
                        "catchcopy": result.catchcopy,
                        "subcopy": result.subcopy,
                        "description": result.description,
                        "serving_tip": result.serving_tip,
                        "theme": result.recommended_theme,
                    }
                    st.success("生成完了！下の編集欄から微調整もできます。")
                except Exception as e:
                    st.error(f"生成中にエラーが発生しました: {e}")

    st.divider()
    st.subheader("2. 仕上がり・デザインの微調整")
    st.caption("ここを書き換えると右側のA4プレビューに即座に反映されます。")

    theme_keys = list(THEMES.keys())
    current_theme_idx = theme_keys.index(st.session_state.pop_data["theme"])

    selected_theme = st.selectbox(
        "デザインテーマ",
        options=theme_keys,
        index=current_theme_idx,
        format_func=lambda k: THEMES[k]["label"],
    )
    st.session_state.pop_data["theme"] = selected_theme

    st.session_state.pop_data["badge"] = st.text_input(
        "上部バッジ", value=st.session_state.pop_data["badge"]
    )
    st.session_state.pop_data["catchcopy"] = st.text_input(
        "主見出し（キャッチコピー）", value=st.session_state.pop_data["catchcopy"]
    )
    st.session_state.pop_data["subcopy"] = st.text_input(
        "サブコピー", value=st.session_state.pop_data["subcopy"]
    )
    st.session_state.pop_data["description"] = st.text_area(
        "紹介文", value=st.session_state.pop_data["description"], height=100
    )
    st.session_state.pop_data["serving_tip"] = st.text_input(
        "おすすめの楽しみ方", value=st.session_state.pop_data["serving_tip"]
    )

with col_preview:
    st.subheader("3. A4タテ 印刷プレビュー")
    a4_html = build_a4_html(
        theme_key=st.session_state.pop_data["theme"],
        badge=st.session_state.pop_data["badge"],
        catchcopy=st.session_state.pop_data["catchcopy"],
        subcopy=st.session_state.pop_data["subcopy"],
        product_name=product_name,
        origin_or_maker=origin_or_maker,
        description=st.session_state.pop_data["description"],
        serving_tip=st.session_state.pop_data["serving_tip"],
        base_price=int(base_price),
        tax_rate=int(tax_rate),
        unit_label=unit_label,
    )
    components.html(a4_html, height=920, scrolling=True)
