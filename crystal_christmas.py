import argparse
import base64
import json
import webbrowser
from pathlib import Path

CONFIG = {
    "page_title": "CRYSTAL CHRISTMAS",
    "turns": 5.4,                 # 螺旋圈数
    "strands": 3,                 # 螺旋光带股数（双层）
    "strand_dots": 1200,          # 每股光带点数
    "tiers": 7,                   # 树裙层数
    "fuzz_dots": 11000,           # 树身冰白浮尘数
    "trunk_orbit_dots": 2600,     # 环绕树干公转上升的梦幻微尘数
    "ground_dots": 4000,          # 地面青绿星尘盘点数
    "ring_count": 20,             # 地面同心青绿涟漪圈数

    "t_vortex": 0.35,             # 树体龙卷开始升起的时刻
    "vortex_dur": 1.85,           # 每个粒子从地面螺旋升到落点所需时间
    "t_meteor": 2.35,             # 流星自左上坠落的时刻
    "t_impact": 3.55,             # 流星砸中树尖的时刻
    "auto_spin": 0.095,            # 星海树自动旋转速度（rad/s），改 0 为纯手动

    "globe_spin": 0.045,          # 观赏模式轨道角速度（rad/s）
    # 音乐接口：文件和开始秒数。仓库不附带音乐，别人可用自己的文件覆盖。
    # 命令行示例：python crystal_christmas.py --opening-audio my_open.mp3 --opening-start 0
    #                                     --finale-audio my_finale.mp3 --finale-start 30
    "opening_audio_file": "《圣诞快乐，劳伦斯先生》_爱给网_aigei_com.mp3",
    "opening_source_start": 0.0,  # 水晶球观赏阶段音乐从该秒数开始
    "finale_audio_file": "Christmas+List-Anson+Seabra.mp3",
    "finale_source_start": 44.0,  # 终曲音乐从该秒数开始播放
    "audio_source_start": 0.0,    # 歌词时间轴的绝对秒数偏移
    "show_tree_gifts": False,     # 撤掉圣诞树上的礼物
    "auto_open_browser": True,
    "output_file": "crystal_christmas.html",
}
# ======================================================================

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<title>__PAGE_TITLE__</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: #020814;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
    color: #eef8ff;
    user-select: none;
    -webkit-user-select: none;
  }
  .stage-canvas {
    position: fixed;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
    touch-action: none;
  }
  #gl-canvas { z-index: 1; }
  #gl-canvas { cursor: grab; }
  #gl-canvas:active { cursor: grabbing; }
  #shatter-plate { z-index: 1; pointer-events: none; }
  #shatter-plate[hidden] { display: none; }
  #finale-shade, #starfield-canvas { z-index: 2; pointer-events: none; }
  #finale-shade {
    position: fixed;
    inset: 0;
    background: radial-gradient(ellipse at 66% 45%, transparent 5%, #010a18a6 90%),
      linear-gradient(0deg, #010510 0%, #040b17de 32%, transparent 76%);
    opacity: 0;
    transition: opacity 0.62s ease-in-out;
  }
  .starfield-finale #finale-shade { opacity: 0.93; }
  #starfield-canvas { z-index: 3; }
  #starfield-canvas[hidden] { display: none; }
  .starfield-finale .crystal-header { opacity: 0; transform: translate(-50%, -8px); }
  .starfield-lyrics {
    position: fixed;
    z-index: 5;
    top: 49%;
    left: clamp(18px, 4.8vw, 96px);
    width: min(42vw, 680px);
    height: min(60vh, 520px);
    transform: translateY(-46%);
    opacity: 0;
    visibility: hidden;
    overflow: hidden;
    pointer-events: none;
    font: 400 clamp(1.05rem, 1.68vw, 1.9rem)/1.3 "Baskerville", "Palatino Linotype", Georgia, serif;
    letter-spacing: .018em;
    color: #dbeaf8;
    text-shadow: 0 1px 8px #02101c, 0 0 20px #376e8d59;
    mask-image: linear-gradient(0deg, transparent 0%, #000 24%, #000 76%, transparent 100%);
    transition: opacity 1s ease, transform 1.05s ease, visibility 1s;
  }
  .starfield-lyrics.visible {
    opacity: 1;
    visibility: visible;
    transform: translateY(-50%);
  }
  .lyric-track {
    position: relative;
    transition: transform .78s cubic-bezier(.22, .77, .27, 1);
  }
  .lyric-pair { padding: .24em 0 .36em; }
  .lyric-pair span {
    display: block;
    overflow-wrap: anywhere;
    transition: opacity .55s ease, color .55s ease, text-shadow .55s ease, transform .55s ease;
  }
  .lyric-pair [lang=en] {
    font-style: italic;
    opacity: .34;
  }
  .lyric-pair [lang=zh] {
    font-family: "Songti SC", "STSong", SimSun, serif;
    font-size: .68em;
    opacity: .24;
    margin-top: .18em;
    letter-spacing: .07em;
  }
  .lyric-pair[aria-current=true] [lang=en] {
    opacity: 1;
    color: #fff3d9;
    text-shadow: 0 1px 8px #02101c, 0 0 24px #ffd9a077;
    transform: translateX(4px);
  }
  .lyric-pair[aria-current=true] [lang=zh] {
    opacity: .82;
    color: #dceeff;
    text-shadow: 0 1px 8px #02101c, 0 0 18px #8fd8ff66;
    transform: translateX(4px);
  }
  @media (max-width: 720px) {
    .starfield-lyrics { left: 16px; width: 64vw; font-size: clamp(.92rem, 3vw, 1.3rem); }
  }
  .gesture-panel {
    position: fixed;
    z-index: 10;
    right: max(12px, 3vw);
    bottom: calc(max(env(safe-area-inset-bottom), 20px) + 78px);
    width: clamp(132px, 15vw, 188px);
    border: 1px solid #b1dffd4d;
    border-radius: 12px;
    overflow: hidden;
    background: #061525ed;
    color: #e3f1fc;
    box-shadow: 0 8px 30px #02101ba8;
    pointer-events: none;
  }
  .gesture-frame { position: relative; aspect-ratio: 4 / 3; background: #081826; }
  .gesture-frame video { display: block; width: 100%; height: 100%; transform: scaleX(-1); }
  .gesture-panel p { padding: 7px 9px; font-size: .78rem; line-height: 1.45; }
  .gesture-charge {
    position: absolute;
    width: 12px;
    height: 12px;
    transform: translate(-50%, -50%);
    border: 1px solid #eafcff;
    border-radius: 50%;
    box-shadow: 0 0 6px #adefff, 0 0 15px #72dbea;
  }
  .gesture-charge.armed {
    background: #fff0c4;
    border-color: #fff4cc;
    box-shadow: 0 0 8px 3px #ffdb8d, 0 0 21px 6px #feba64a3;
  }
  .tree-gifts { position: fixed; inset: 0; z-index: 7; pointer-events: none; }
  .tree-gift {
    position: absolute;
    top: 0;
    left: 0;
    display: grid;
    place-items: center;
    width: 44px;
    height: 44px;
    border: 0;
    border-radius: 10px;
    background: transparent;
    color: #ffecaf;
    cursor: pointer;
    pointer-events: auto;
    touch-action: manipulation;
  }
  .tree-gift[hidden] { display: none; }
  .tree-gift:focus-visible { outline: 2px solid #ffe6ad; outline-offset: 2px; }
  .gift-pack {
    position: relative;
    width: 22px;
    height: 17px;
    border: 1px solid #fff0cbaf;
    border-radius: 3px;
    background: linear-gradient(90deg, transparent 41%, #fff0c5 42% 59%, transparent 60%),
      linear-gradient(180deg, #fff1cd59, transparent 53%), var(--gift-color, #a34052);
    box-shadow: 0 0 10px #ffc97993, inset 0 -4px #14092954, 0 3px 5px #021928a8;
    transition: filter .22s ease, transform .22s ease;
  }
  .gift-pack::before, .gift-pack::after {
    position: absolute;
    top: -7px;
    width: 8px;
    height: 5px;
    content: "";
    border: 1px solid #ffe4a2;
    border-radius: 55%;
    filter: drop-shadow(0 0 3px #ffd777);
  }
  .gift-pack::before { left: 2px; transform: rotate(24deg); }
  .gift-pack::after { right: 2px; transform: rotate(-24deg); }
  .tree-gift::before {
    content: "";
    position: absolute;
    top: 0;
    left: 50%;
    width: 1px;
    height: 10px;
    background: linear-gradient(transparent, #ffe6abbd);
  }
  .tree-gift:hover .gift-pack, .tree-gift:focus-visible .gift-pack {
    filter: brightness(1.35);
    transform: scale(1.12);
  }
  .gift-letter {
    max-width: min(440px, calc(100vw - 36px));
    max-height: calc(100dvh - 30px);
    margin: auto;
    padding: clamp(24px, 5vw, 44px);
    border: 1px solid #efce945e;
    border-radius: 18px;
    color: #fff0d4;
    background: radial-gradient(ellipse at 50% 0%, #244956, transparent 66%), #0c1e2d;
    box-shadow: 0 18px 72px #000b;
    text-align: center;
  }
  .gift-letter[open] { animation: unfold-letter .40s ease-out both; }
  .gift-letter::backdrop { background: #010917a8; backdrop-filter: blur(4px); }
  .gift-letter h2 { font-size: clamp(1.35rem, 4.8vw, 2rem); font-weight: 500; margin: 5px 0 18px; }
  .gift-letter p { color: #e6edf5; line-height: 1.85; }
  .gift-letter form { margin-top: 24px; }
  .gift-letter button {
    border: 1px solid #efce9475;
    border-radius: 999px;
    background: #f2cc7822;
    padding: 10px 24px;
    color: #fff0d4;
    font: inherit;
    cursor: pointer;
  }
  .gift-letter button:focus-visible { outline: 2px solid #ffe6ad; outline-offset: 3px; }
  @keyframes unfold-letter {
    from { opacity: 0; transform: translateY(9px) scale(.96); }
    to { opacity: 1; transform: none; }
  }
  @media (max-width: 720px) {
    .gesture-panel { width: 124px; bottom: calc(max(env(safe-area-inset-bottom), 14px) + 119px); }
    .starfield-lyrics {
      width: 45vw;
      left: 4.5vw;
      font-size: clamp(1rem, 4.4vw, 1.4rem);
      height: min(49vh, 400px);
      line-height: 1.35;
      letter-spacing: .01em;
    }
  }
  @media (max-height: 490px) and (orientation: landscape) {
    .gesture-panel { width: 120px; right: 18vw; bottom: 8px; }
    .starfield-lyrics {
      left: 4vw;
      width: 27vw;
      font-size: clamp(.92rem, 2.38vw, 1.4rem);
      height: 53vh;
      line-height: 1.28;
    }
    .starfield-lyrics p + p { margin-top: .30em; }
  }
  @media (prefers-reduced-motion: reduce) {
    #finale-shade, .starfield-lyrics, .lyric-track { transition-duration: .25s; }
    .gift-letter[open] { animation: none; }
  }

  /* 顶部高端典藏橱窗标题（精雕衬线 + 香槟浅金微光 + 菱星分割装饰） */
  .crystal-header {
    position: fixed;
    top: max(env(safe-area-inset-top), clamp(22px, 4.2vh, 48px));
    left: 50%;
    transform: translateX(-50%);
    z-index: 15;
    text-align: center;
    pointer-events: none;
    width: min(92vw, 640px);
    display: flex;
    flex-direction: column;
    align-items: center;
    transition: opacity 0.95s cubic-bezier(0.22, 1, 0.36, 1), transform 0.95s cubic-bezier(0.22, 1, 0.36, 1);
  }
  .crystal-header h1 {
    font: 400 clamp(1.4rem, 3.3vw, 3.5rem)/1.08 "Baskerville", "Times New Roman", serif;
    letter-spacing: 0.22em;
    padding-left: 0.22em;
    color: #f6ecda;
    text-shadow: 0 0 28px #abc6ea42, 0 2px 8px #020814;
  }
  .crystal-header p {
    margin-top: clamp(10px, 1.6vh, 19px);
    font: 400 clamp(0.83rem, 1.2vw, 1rem)/1.4 "Songti SC", SimSun, serif;
    color: #c1cedc;
    letter-spacing: 0.19em;
    padding-left: 0.19em;
  }
  /* 左上角古典希腊风动态标题 */
  .greek-greeting {
    position: fixed;
    top: max(env(safe-area-inset-top), clamp(18px, 3.2vh, 36px));
    left: clamp(18px, 3.2vw, 54px);
    z-index: 16;
    pointer-events: none;
    font: 400 clamp(1.05rem, 1.75vw, 1.85rem)/1.2 "Palatino Linotype", "Book Antiqua", "Baskerville", Georgia, serif;
    font-variant: small-caps;
    letter-spacing: .14em;
    background: linear-gradient(100deg, #f3e2bd 0%, #fff8e8 26%, #b9e8ef 52%, #fff8e8 76%, #f3e2bd 100%);
    background-size: 220% 100%;
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
    -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 2px 10px #04101f) drop-shadow(0 0 16px #9fd9e855);
    opacity: 0;
    transition: opacity .8s ease;
    animation: greekShimmer 7s ease-in-out infinite, greekFloat 5.5s ease-in-out infinite;
  }
  .starfield-finale .greek-greeting { opacity: 1; }
  .greek-greeting::after {
    content: "";
    display: block;
    width: 62%;
    height: 1px;
    margin-top: .35em;
    background: linear-gradient(90deg, transparent, #d9f4ff88, transparent);
    animation: greekRule 4s ease-in-out infinite;
  }
  @keyframes greekShimmer {
    0%, 100% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
  }
  @keyframes greekFloat {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-3px); }
  }
  @keyframes greekRule {
    0%, 100% { opacity: .35; transform: scaleX(.85); }
    50% { opacity: .9; transform: scaleX(1); }
  }

  /* 歌词触发：粒子汇聚成封闭圣诞信封，点击后展开贺卡 */
  .christmas-card {
    position: fixed;
    inset: 0;
    z-index: 14;
    visibility: hidden;
    pointer-events: none;
  }
  .christmas-card.visible { visibility: visible; }
  .card-envelope, .greeting-card {
    position: absolute;
    left: 50%;
    top: 50%;
    opacity: 0;
    transform: translate(-50%, -50%) scale(.9);
    transition: opacity .8s ease, transform .9s cubic-bezier(.2,.78,.22,1);
  }
  .christmas-card.visible .card-envelope {
    opacity: 1;
    transform: translate(-50%, -50%) scale(1);
    pointer-events: auto;
  }
  .card-envelope {
    width: min(360px, calc(100vw - 40px));
    aspect-ratio: 1.55;
    overflow: hidden;
    border: 2px solid #d9b46b;
    border-radius: 10px;
    background: linear-gradient(160deg, #1a5b4b 0%, #0e3b31 100%);
    box-shadow: 0 20px 60px #000b, 0 0 46px #8fd8ff55;
    cursor: pointer;
  }
  .card-envelope:focus-visible { outline: 2px solid #ffe6ad; outline-offset: 4px; }
  .envelope-flap {
    position: absolute;
    z-index: 3;
    top: 0; left: 0; right: 0;
    height: 62%;
    background: linear-gradient(180deg, #2b7060, #14513f);
    clip-path: polygon(0 0, 100% 0, 50% 100%);
    transform-origin: top center;
    transition: transform .8s cubic-bezier(.2,.78,.22,1), opacity .8s ease;
  }
  .envelope-face {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: flex-end;
    padding-bottom: 14px;
    background:
      radial-gradient(circle at 14% 24%, #ffffffb0 0 1px, transparent 2px),
      radial-gradient(circle at 84% 34%, #ffffff90 0 1px, transparent 2px),
      radial-gradient(circle at 70% 78%, #ffffff80 0 1px, transparent 2px);
  }
  .env-snow {
    position: absolute;
    color: #d9f4ff;
    font-size: 1.1rem;
    opacity: .8;
  }
  .env-snow-a { top: 12px; left: 18px; }
  .env-snow-b { top: 26px; right: 20px; font-size: .8rem; }
  .card-tree { width: 40px; height: 48px; position: absolute; right: 22px; bottom: 12px; }
  .env-title {
    font: 400 clamp(1.05rem, 1.8vw, 1.4rem)/1.2 "Baskerville", "Palatino Linotype", Georgia, serif;
    letter-spacing: .08em;
    color: #f6e2ad;
  }
  .env-sub {
    margin-top: 4px;
    font: 400 .78rem/1.4 "Songti SC", SimSun, serif;
    color: #bfe2d6;
    letter-spacing: .16em;
  }
  .env-heart-sticker {
    position: absolute;
    z-index: 4;
    top: 46%;
    left: 50%;
    width: 58px; height: 58px;
    margin: -29px 0 0 -29px;
    display: grid;
    place-items: center;
    border: 2px solid #f7e2b6;
    border-radius: 50%;
    background: radial-gradient(circle at 34% 28%, #e7877c, #b52f3a 76%);
    color: #fff6e4;
    font-size: 1.9rem;
    line-height: 1;
    box-shadow: 0 4px 12px #0008, inset 0 0 0 2px #ffffff2e;
  }
  .env-hint {
    position: absolute;
    left: 0; right: 0; bottom: 6px;
    text-align: center;
    font: 400 .68rem/1 "Songti SC", SimSun, serif;
    color: #9fc7bb;
    letter-spacing: .12em;
  }
  .christmas-card.open .card-envelope {
    opacity: 0;
    transform: translate(-50%, -50%) scale(.86) translateY(18px);
    pointer-events: none;
  }
  .christmas-card.open .envelope-flap {
    transform: translateY(-92%) rotateX(55deg);
    opacity: .25;
  }
  .greeting-card {
    width: min(470px, calc(100vw - 34px));
    max-height: min(82vh, 720px);
    overflow-y: auto;
    padding: clamp(24px, 3.4vw, 38px) clamp(22px, 3.8vw, 42px) clamp(26px, 3.2vw, 38px);
    border: 2px solid #b88c55;
    border-radius: 12px;
    background:
      radial-gradient(circle at 12% 16%, #ffffffb0 0 1px, transparent 2px),
      radial-gradient(circle at 86% 22%, #ffffff96 0 1px, transparent 2px),
      radial-gradient(circle at 74% 86%, #ffffff8a 0 1px, transparent 2px),
      radial-gradient(ellipse at 50% 0%, #ffffff5c, transparent 60%),
      linear-gradient(155deg, #fffaf1 0%, #f6ecd9 56%, #e9dcc4 100%);
    color: #48372c;
    box-shadow: 0 24px 72px #000b, 0 0 52px #9fd9e855;
    font-family: "Baskerville", "Palatino Linotype", Georgia, "Songti SC", serif;
  }
  .christmas-card.open .greeting-card {
    opacity: 1;
    transform: translate(-50%, -50%) scale(1);
    pointer-events: auto;
  }
  .card-close {
    position: absolute;
    top: 8px; right: 12px;
    border: 0;
    background: transparent;
    color: #9c7652;
    font-size: 1.3rem;
    line-height: 1;
    cursor: pointer;
  }
  .card-header {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: .7em;
    color: #a8604f;
    font-size: clamp(1rem, 1.7vw, 1.28rem);
    letter-spacing: .12em;
  }
  .card-header .card-snow { color: #4b8a80; font-size: .9em; }
  .card-heart-sticker {
    width: 46px; height: 46px;
    margin: 12px auto 14px;
    display: grid;
    place-items: center;
    border: 2px solid #f7e2b6;
    border-radius: 50%;
    background: radial-gradient(circle at 34% 28%, #e7877c, #b52f3a 76%);
    color: #fff6e4;
    font-size: 1.45rem;
    box-shadow: 0 3px 10px #0005, inset 0 0 0 2px #ffffff2e;
  }
  .letter-salutation {
    font-size: clamp(1.02rem, 1.6vw, 1.3rem);
    color: #8a5a3c;
    margin-bottom: 16px;
    letter-spacing: .04em;
  }
  .letter-body p {
    font-family: "Songti SC", "STSong", SimSun, serif;
    font-size: clamp(.92rem, 1.25vw, 1.06rem);
    line-height: 1.9;
    margin: .34em 0;
    color: #47372d;
    letter-spacing: .03em;
    opacity: 0;
    transform: translateY(12px);
  }
  .christmas-card.open .letter-body p {
    animation: letterLineIn 1.15s cubic-bezier(.2,.75,.25,1) forwards;
    animation-delay: calc(var(--i) * 1.35s + .45s);
  }
  .letter-sign {
    margin-top: 18px;
    text-align: right;
    font-size: clamp(.9rem, 1.2vw, 1rem);
    font-style: italic;
    color: #8a6547;
    letter-spacing: .06em;
    opacity: 0;
    transform: translateY(12px);
  }
  .christmas-card.open .letter-sign {
    animation: letterLineIn 1.15s cubic-bezier(.2,.75,.25,1) forwards;
    animation-delay: 9.9s;
  }
  @keyframes letterLineIn {
    to { opacity: 1; transform: none; }
  }
  @media (max-width: 720px) {
    .card-envelope { width: min(320px, calc(100vw - 32px)); }
    .greeting-card { width: min(360px, calc(100vw - 24px)); max-height: 76vh; }
  }

  /* 底部居中简约玻璃拟态交互控制栏 */
  .bottom-dock {
    position: fixed;
    left: 50%;
    bottom: max(env(safe-area-inset-bottom), clamp(14px, 3.1vh, 34px));
    transform: translateX(-50%);
    z-index: 20;
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    align-items: center;
    gap: 7px;
    width: max-content;
    max-width: calc(100vw - 24px);
    padding: 6px;
    border-radius: 14px;
    background: rgba(5, 16, 30, 0.84);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(176, 224, 252, 0.20);
    box-shadow: 0 12px 36px rgba(0, 6, 18, 0.52);
  }
  .bottom-dock button,
  .bottom-dock label {
    background: rgba(180, 226, 255, 0.08);
    color: #e6f5ff;
    border: 1px solid rgba(180, 226, 255, 0.22);
    border-radius: 8px;
    min-height: 42px;
    padding: 6px clamp(8px, 1.2vw, 16px);
    font-size: 0.875rem;
    letter-spacing: 0.03em;
    cursor: pointer;
    white-space: nowrap;
    transition: background 0.2s, border-color 0.2s, transform 0.15s, color 0.2s;
  }
  .bottom-dock button:hover,
  .bottom-dock label:hover {
    background: rgba(140, 214, 255, 0.20);
    border-color: rgba(205, 242, 255, 0.56);
    color: #ffffff;
  }
  .bottom-dock button:active { transform: scale(0.95); }
  .bottom-dock button.active {
    background: rgba(183, 218, 240, 0.14);
    border-color: rgba(195, 220, 235, 0.36);
    color: #f5edda;
  }
  .bottom-dock button.color-choice.active {
    background: rgba(150, 232, 235, 0.20);
    border-color: rgba(168, 244, 240, 0.66);
    color: #e8ffff;
  }
  .bottom-dock button#btn-color-pink.active {
    background: rgba(255, 148, 206, 0.24);
    border-color: rgba(255, 186, 224, 0.78);
    color: #ffe4f4;
  }
  .bottom-dock button:focus-visible { outline: 2px solid #f6dbab; outline-offset: 2px; }
  .bottom-dock button:disabled { opacity: 0.48; cursor: default; }
  .bottom-dock [hidden] { display: none !important; }
  .glass-status {
    position: fixed;
    bottom: calc(max(env(safe-area-inset-bottom), clamp(14px, 3.1vh, 34px)) + 68px);
    left: 50%;
    z-index: 15;
    width: max-content;
    max-width: 90vw;
    transform: translateX(-50%);
    color: #e6e0d5;
    font-size: .875rem;
    text-shadow: 0 1px 7px #061426, 0 1px 16px #061426;
    pointer-events: none;
    text-align: center;
  }
  @media (max-width: 540px) {
    .glass-status { bottom: calc(max(env(safe-area-inset-bottom), 14px) + 115px); }
  }
  @media (max-height: 440px) and (orientation: landscape) {
    .glass-status { bottom: 3vh; }
  }
  @media (max-height: 440px) and (orientation: landscape) {
    .crystal-header { left: 17%; top: 36%; width: 29%; }
    .crystal-header h1 { font-size: 1.2rem; }
    .crystal-header p { letter-spacing: 0.05em; }
    .bottom-dock { left: 83%; top: 50%; bottom: auto; width: 116px; transform: translate(-50%, -50%); }
    .bottom-dock button { width: 100%; }
  }
  .bottom-dock button.primary-action {
    background: linear-gradient(135deg, rgba(196, 152, 82, 0.42), rgba(146, 102, 46, 0.52));
    border-color: rgba(242, 208, 146, 0.68);
    color: #fff6e2;
    font-weight: 500;
  }
  .bottom-dock button.primary-action:hover {
    background: linear-gradient(135deg, rgba(218, 174, 98, 0.58), rgba(168, 120, 56, 0.68));
    border-color: rgba(255, 228, 174, 0.92);
  }
  @media (max-width: 720px) {
    .bottom-dock { gap: 4px; }
  }
</style>
</head>
<body>
<canvas id="gl-canvas" class="stage-canvas"></canvas>
<canvas id="shatter-plate" class="stage-canvas" aria-hidden="true" hidden></canvas>
<div id="finale-shade" aria-hidden="true"></div>
<canvas id="starfield-canvas" class="stage-canvas" aria-hidden="true" hidden></canvas>
<blockquote id="starfield-lyrics" class="starfield-lyrics" aria-hidden="true">
 <div id="lyric-track" class="lyric-track">
  <p class="lyric-pair">
    <span lang="en">I tried to make my Christmas list</span>
    <span lang="zh">我试着写下我的圣诞愿望</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">But I don't want a single gift</span>
    <span lang="zh">但我什么礼物也不想要</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">'Cause I've got everything I need</span>
    <span lang="zh">因为我已拥有了想要的一切</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">So I won't ask for anything</span>
    <span lang="zh">所以我什么都不会要</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">No shiny toys or fancy things</span>
    <span lang="zh">不需要崭新的玩具 也不要别的新奇玩意儿</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">'Cause I've got everything I need</span>
    <span lang="zh">因为我已拥有了想要的一切</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">With you here next to me</span>
    <span lang="zh">有你陪在我的身边</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">There's a sleigh up in the sky</span>
    <span lang="zh">天空中有一架雪橇飞过</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">With presents piled high</span>
    <span lang="zh">上面的礼物堆成了一座小山</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">But none of them are mine tonight</span>
    <span lang="zh">但是今夜 它们不属于我</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">'Cause my gift doesn't need a bow</span>
    <span lang="zh">因为我的礼物不需要蝴蝶结装扮</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">It's perfect on its own</span>
    <span lang="zh">这个礼物本身就足够好看</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">And I just wanna hold it tight</span>
    <span lang="zh">今晚我只想将它紧紧抱住</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">So don't ask me what I want this year</span>
    <span lang="zh">所以不要问我 今年的愿望是什么</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">'Cause you already know</span>
    <span lang="zh">因为你心里早已有了答案</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">I tried to make my Christmas list</span>
    <span lang="zh">我想把圣诞愿望写下来</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">But I don't want a single gift</span>
    <span lang="zh">但我什么礼物都不需要</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">'Cause I've got everything I need</span>
    <span lang="zh">因为我已经拥有了想要的一切</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">So I won't ask for anything</span>
    <span lang="zh">所以我什么都不想要</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">No shiny toys or fancy things</span>
    <span lang="zh">不需要崭新的玩具 也不要别的新奇玩意儿</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">'Cause I've got everything I need</span>
    <span lang="zh">因为我已拥有了想要的一切</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">I could lie and say I want a sweater</span>
    <span lang="zh">我可以撒谎 说我想要一件漂亮的毛衣</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">A holiday to warmer weather</span>
    <span lang="zh">说我希望今年圣诞天气可以暖和一点</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">But that's just not the truth</span>
    <span lang="zh">但这些都不是真的</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">Because all of Santa's elves could never</span>
    <span lang="zh">因为今晚 圣诞老人的小矮人们</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">Make a gift for me that's better</span>
    <span lang="zh">无论如何 也无法给我一个</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">Than this night with you</span>
    <span lang="zh">比你更好的礼物</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">I don't want something new</span>
    <span lang="zh">我不想要新东西</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">I just want you</span>
    <span lang="zh">我只想要你</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">I tried to make my Christmas list</span>
    <span lang="zh">我想把圣诞愿望写下来</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">But I don't want a single gift</span>
    <span lang="zh">但我什么礼物也不需要</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">'Cause I've got everything I need</span>
    <span lang="zh">因为我已经拥有了想要的一切</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">So I won't ask for anything</span>
    <span lang="zh">所以我什么都不会要</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">No shiny toys or fancy things</span>
    <span lang="zh">不需要崭新的玩具 也不要别的新奇玩意儿</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">'Cause I've got everything I need</span>
    <span lang="zh">因为我已拥有了想要的一切</span>
  </p>
  <p class="lyric-pair">
    <span lang="en">With you here next to me</span>
    <span lang="zh">因为你在我的身边</span>
  </p>
 </div>
</blockquote>
<audio id="opening-track" autoplay loop preload="auto" src="__OPENING_AUDIO_URI__"></audio>
<audio id="finale-track" preload="auto" src="__FINALE_AUDIO_URI__"></audio>
<aside id="gesture-panel" class="gesture-panel" aria-label="手势烟花" hidden>
  <div id="gesture-frame" class="gesture-frame" hidden>
    <video id="gesture-video" playsinline muted aria-label="镜像摄像头预览"></video>
    <i id="gesture-charge" class="gesture-charge" aria-hidden="true" hidden></i>
  </div>
  <p id="gesture-feedback" role="status" aria-live="polite"></p>
</aside>
<div id="tree-gifts" class="tree-gifts" role="group" aria-label="树上的圣诞礼物" hidden></div>
<dialog id="gift-letter" class="gift-letter" aria-labelledby="gift-letter-title" aria-describedby="gift-letter-body">
  <h2 id="gift-letter-title"></h2>
  <p id="gift-letter-body"></p>
  <form method="dialog"><button autofocus>收下祝福</button></form>
</dialog>

<div id="lyric-card" class="christmas-card" aria-hidden="true">
  <div id="card-envelope" class="card-envelope" role="button" tabindex="0" aria-expanded="false" aria-label="打开圣诞贺卡">
    <div class="envelope-flap"></div>
    <div class="envelope-face">
      <span class="env-snow env-snow-a" aria-hidden="true">❄</span>
      <span class="env-snow env-snow-b" aria-hidden="true">✦</span>
      <svg class="card-tree" viewBox="0 0 40 48" aria-hidden="true">
        <path d="M20 2 L31 18 L25 18 L34 32 L6 32 L15 18 L9 18 Z" fill="#d8f0dc"/>
        <rect x="17" y="32" width="6" height="8" fill="#c8a05a"/>
        <circle cx="20" cy="6" r="2.4" fill="#f6d16b"/>
      </svg>
      <div class="env-title">Merry Christmas</div>
      <div class="env-sub">一封给你的信</div>
      <div class="env-hint">轻触开启</div>
    </div>
    <div class="env-heart-sticker" aria-hidden="true">♥</div>
  </div>
  <div class="greeting-card">
    <button id="card-close" class="card-close" aria-label="关闭贺卡">×</button>
    <div class="card-header">
      <span class="card-snow" aria-hidden="true">❄</span>
      <span>Merry Christmas</span>
      <span class="card-snow" aria-hidden="true">❄</span>
    </div>
    <div class="card-heart-sticker" aria-hidden="true">♥</div>
    <div class="letter-salutation">to 我爱的人和爱我的人</div>
    <div class="letter-body">
      <p style="--i:0">愿你这一年的奔波都有回应</p>
      <p style="--i:1">愿冬夜里的灯总为你亮着</p>
      <p style="--i:2">愿你被温柔以待，也有余力温柔别人</p>
      <p style="--i:3">愿所有想念都能抵达，所有等待都有归期</p>
      <p style="--i:4">不必向圣诞老人许愿</p>
      <p style="--i:5">你想要的，已经在你身边</p>
      <p style="--i:6">愿你平安喜乐，四季常安♥。</p>
    </div>
    <div class="letter-sign">from 北极探险家</div>
  </div>
</div>

<div class="greek-greeting" aria-label="Merry Christmas">Merry Christmas</div>
<header class="crystal-header" id="crystal-header">
  <h1>CRYSTAL CHRISTMAS</h1>
  <p>把一整个冬天，收藏进水晶球里。</p>
</header>

<div class="bottom-dock" role="group" aria-label="水晶球观赏控制">
  <button id="btn-autorotate" aria-pressed="true">暂停旋转</button>
  <button id="btn-reset-view">复位视角</button>
  <button id="btn-snow" class="active" aria-pressed="true">雪花: 开</button>
  <button id="btn-lights" class="active" aria-pressed="true">灯光: 开</button>
  <button id="btn-color-ice" class="color-choice active" aria-pressed="true">颜色: 冰蓝</button>
  <button id="btn-color-pink" class="color-choice" aria-pressed="false">颜色: 粉红</button>
  <button id="btn-break" class="primary-action" aria-describedby="glass-status">轻触水晶球</button>
  <button id="btn-music">播放开场音乐</button>
  <button id="btn-gesture" aria-pressed="false" hidden>手势烟花</button>
  <button id="btn-replay" hidden>重置水晶球</button>
</div>
<div id="glass-status" class="glass-status" role="status" aria-live="polite"></div>

__THREE_SCRIPT__
<script>
(function loadThree(urls, cb) {
  let idx = 0;
  function tryNext() {
    if (window.THREE) { cb(); return; }
    if (idx >= urls.length) {
      document.querySelector(".crystal-header p").textContent = "未能加载 Three.js，请检查网络连接后刷新页面";
      return;
    }
    const s = document.createElement("script");
    s.src = urls[idx++];
    s.onload = cb;
    s.onerror = tryNext;
    document.head.appendChild(s);
  }
  tryNext();
})([
  "https://cdn.jsdelivr.net/npm/three@0.147.0/build/three.min.js",
  "https://unpkg.com/three@0.147.0/build/three.min.js"
], function startApp() {

const CFG = __CONFIG_JSON__;
THREE.ColorManagement.legacyMode = false;
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
const glCanvas = document.getElementById("gl-canvas");

const btnAutoRotate = document.getElementById("btn-autorotate");
const btnResetView = document.getElementById("btn-reset-view");
const btnSnow = document.getElementById("btn-snow");
const btnLights = document.getElementById("btn-lights");
const btnColorIce = document.getElementById("btn-color-ice");
const btnColorPink = document.getElementById("btn-color-pink");
const btnBreak = document.getElementById("btn-break");
const btnMusic = document.getElementById("btn-music");
const btnGesture = document.getElementById("btn-gesture");
const btnReplay = document.getElementById("btn-replay");
let width = 0, height = 0;

function makeRng(seed) {
  let s = seed >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}

// ================= 1. Three.js 电影级渲染器、雾效与冷暖对比布光（V12 美术升级） =================
const isMobileDevice = /Mobi|Android|iPhone|iPad/i.test(navigator.userAgent) || window.innerWidth < 768;
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: true, powerPreference: "high-performance" });
} catch (error) {
  document.querySelector(".crystal-header p").textContent = "当前浏览器无法启用 WebGL。";
  document.querySelector(".bottom-dock").hidden = true;
  return;
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isMobileDevice ? 1.25 : 1.65));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.97;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.shadowMap.autoUpdate = false;
renderer.shadowMap.needsUpdate = true;
if (THREE.sRGBEncoding) renderer.outputEncoding = THREE.sRGBEncoding;

const glScene = new THREE.Scene();
glScene.background = new THREE.Color(0x07172a);
glScene.fog = new THREE.FogExp2(0x07172a, 0.048);

const glCamera = new THREE.PerspectiveCamera(36, 1, 0.1, 160);

// 以低分辨率提取高亮，再在合成前柔化，保留松针与木屋的细节。
const bloomType = renderer.capabilities.isWebGL2 && renderer.extensions.has("EXT_color_buffer_float")
  ? THREE.HalfFloatType
  : THREE.UnsignedByteType;
const crystalImage = new THREE.WebGLRenderTarget(1, 1, { type: bloomType });
if (renderer.capabilities.isWebGL2) crystalImage.samples = isMobileDevice ? 2 : 4;
const glowImage = new THREE.WebGLRenderTarget(1, 1, { type: bloomType, depthBuffer: false });
const glowScratch = glowImage.clone();
const postScene = new THREE.Scene();
const postCamera = new THREE.Camera();
const postVertex = `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`;
const blurMaterial = new THREE.ShaderMaterial({
  depthTest: false, depthWrite: false, toneMapped: false,
  uniforms: {
    uImage: { value: null },
    uStep: { value: new THREE.Vector2() },
    uExtract: { value: 1 },
    uThreshold: { value: bloomType === THREE.HalfFloatType ? 0.92 : 0.72 }
  },
  vertexShader: postVertex,
  fragmentShader: `
    uniform sampler2D uImage;
    uniform vec2 uStep;
    uniform int uExtract;
    uniform float uThreshold;
    varying vec2 vUv;
    vec3 sampleLight(vec2 uv) {
      vec3 color = texture2D(uImage, uv).rgb;
      if (uExtract == 0) return color;
      float peak = max(color.r, max(color.g, color.b));
      float low = min(color.r, min(color.g, color.b));
      float strength = smoothstep(uThreshold - 0.1, uThreshold + 0.28, peak);
      return min(color, vec3(3.0)) * strength * (0.16 + 0.84 * (1.0 - low / max(peak, 0.001)));
    }
    void main() {
      vec3 glow = sampleLight(vUv) * 0.227027;
      glow += (sampleLight(vUv + uStep * 1.384615) + sampleLight(vUv - uStep * 1.384615)) * 0.316216;
      glow += (sampleLight(vUv + uStep * 3.230769) + sampleLight(vUv - uStep * 3.230769)) * 0.070270;
      gl_FragColor = vec4(glow, 1.0);
    }
  `
});
const compositeMaterial = new THREE.ShaderMaterial({
  depthTest: false, depthWrite: false,
  uniforms: {
    uImage: { value: crystalImage.texture },
    uGlow: { value: glowImage.texture },
    uAspect: { value: 1 }
  },
  vertexShader: postVertex,
  fragmentShader: `
    uniform sampler2D uImage;
    uniform sampler2D uGlow;
    uniform float uAspect;
    varying vec2 vUv;
    void main() {
      vec3 rgb = texture2D(uImage, vUv).rgb + texture2D(uGlow, vUv).rgb * 0.32;
      vec2 point = (vUv - 0.5) * vec2(clamp(uAspect, 0.8, 1.35), 1.0);
      rgb *= 1.0 - 0.29 * smoothstep(0.27, 0.79, length(point));
      gl_FragColor = vec4(rgb, 1.0);
      #include <tonemapping_fragment>
      #include <encodings_fragment>
    }
  `
});
const postQuad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), compositeMaterial);
postQuad.frustumCulled = false;
postScene.add(postQuad);

function resizeCrystalImage(width, height) {
  const resolution = renderer.getPixelRatio();
  crystalImage.setSize(Math.round(width * resolution), Math.round(height * resolution));
  const glowWidth = Math.max(1, Math.round(width / 4));
  const glowHeight = Math.max(1, Math.round(height / 4));
  glowImage.setSize(glowWidth, glowHeight);
  glowScratch.setSize(glowWidth, glowHeight);
  compositeMaterial.uniforms.uAspect.value = width / Math.max(1, height);
}

function renderCrystal() {
  renderer.setRenderTarget(crystalImage);
  renderer.render(glScene, glCamera);

  const blur = blurMaterial.uniforms;
  postQuad.material = blurMaterial;
  blur.uImage.value = crystalImage.texture;
  blur.uExtract.value = 1;
  blur.uStep.value.set(1 / glowImage.width, 0);
  renderer.setRenderTarget(glowScratch);
  renderer.render(postScene, postCamera);

  blur.uImage.value = glowScratch.texture;
  blur.uExtract.value = 0;
  blur.uStep.value.set(0, 1 / glowImage.height);
  renderer.setRenderTarget(glowImage);
  renderer.render(postScene, postCamera);

  postQuad.material = compositeMaterial;
  renderer.setRenderTarget(null);
  renderer.render(postScene, postCamera);
}

// 轨道相机控制状态
const DEFAULT_ORBIT = { theta: 0.08, phi: 1.43, radius: 13.45, lookAtY: 0.10 };
const orbit = {
  theta: DEFAULT_ORBIT.theta, phi: DEFAULT_ORBIT.phi, radius: DEFAULT_ORBIT.radius,
  targetTheta: DEFAULT_ORBIT.theta, targetPhi: DEFAULT_ORBIT.phi, targetRadius: DEFAULT_ORBIT.radius,
  targetLookAtY: DEFAULT_ORBIT.lookAtY,
  lookAt: new THREE.Vector3(0, DEFAULT_ORBIT.lookAtY, 0)
};

// 高端橱窗环境反射贴图（左上柔白主光源 + 右上四格窗反射 + 两侧冰蓝轮廓）
function createLuxuryEnvMap() {
  const c = document.createElement("canvas"); c.width = 1024; c.height = 512;
  const g = c.getContext("2d");

  const sky = g.createLinearGradient(0, 0, 0, 512);
  sky.addColorStop(0.0, "#031024");
  sky.addColorStop(0.32, "#0b2a4a");
  sky.addColorStop(0.58, "#153d62");
  sky.addColorStop(0.82, "#0b1c30");
  sky.addColorStop(1.0, "#040b16");
  g.fillStyle = sky; g.fillRect(0, 0, 1024, 512);

  // 右上方橱窗反射源
  g.save();
  g.translate(720, 128); g.rotate(0.14);
  const wG = g.createLinearGradient(0, -46, 0, 46);
  wG.addColorStop(0, "rgba(246, 252, 255, 0.94)");
  wG.addColorStop(1, "rgba(176, 226, 255, 0.60)");
  g.fillStyle = wG;
  g.fillRect(-70, -40, 62, 34); g.fillRect(8, -40, 62, 34);
  g.fillRect(-70, 6, 62, 34);   g.fillRect(8, 6, 62, 34);
  g.restore();

  // 左上柔白主高光 + 冰蓝极光反光 + 下方暖金补光
  [
    [280, 118, 130, "rgba(255, 255, 255, 0.88)"],
    [512, 95,  180, "rgba(96, 224, 255, 0.62)"],
    [140, 275, 115, "rgba(255, 218, 148, 0.65)"],
    [880, 290, 120, "rgba(255, 202, 124, 0.62)"],
    [512, 420, 180, "rgba(130, 200, 255, 0.28)"]
  ].forEach(([x, y, r, col]) => {
    const gr = g.createRadialGradient(x, y, 4, x, y, r);
    gr.addColorStop(0, col); gr.addColorStop(1, "rgba(0,0,0,0)");
    g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill();
  });

  const tex = new THREE.CanvasTexture(c);
  tex.mapping = THREE.EquirectangularReflectionMapping;
  if (THREE.sRGBEncoding) tex.encoding = THREE.sRGBEncoding;
  if (THREE.PMREMGenerator) {
    const pmrem = new THREE.PMREMGenerator(renderer);
    pmrem.compileEquirectangularShader();
    const rt = pmrem.fromEquirectangular(tex);
    tex.dispose(); pmrem.dispose();
    return rt.texture;
  }
  return tex;
}

const envTex = createLuxuryEnvMap();
glScene.environment = envTex;

// 电影级冷暖对比布光
glScene.add(new THREE.HemisphereLight(0x84c6ff, 0x16243a, 0.78));

const shadowSize = isMobileDevice ? 768 : 1536;
const keyLight = new THREE.DirectionalLight(0xeef7ff, 1.38);
keyLight.position.set(-5.6, 8.6, 6.6);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(shadowSize, shadowSize);
keyLight.shadow.camera.near = 1; keyLight.shadow.camera.far = 26;
keyLight.shadow.camera.left = -5.2; keyLight.shadow.camera.right = 5.2;
keyLight.shadow.camera.top = 5.2; keyLight.shadow.camera.bottom = -5.2;
keyLight.shadow.bias = -0.0004;
glScene.add(keyLight);

// 勾勒红木底座与香槟金雕花的暖辅光
const goldFillLight = new THREE.DirectionalLight(0xffddb2, 0.48);
goldFillLight.position.set(5.4, 1.6, 6.0);
glScene.add(goldFillLight);

// 自然清冷月光轮廓背光（去霓虹化，保留通透立体层次）
const backRimLight = new THREE.DirectionalLight(0xb9dfff, 1.02);
backRimLight.position.set(2.8, 4.6, -7.8);
glScene.add(backRimLight);

const leftRimLight = new THREE.DirectionalLight(0xb9cce0, 0.42);
leftRimLight.position.set(-6.8, 2.8, -4.5);
glScene.add(leftRimLight);

const ambientIceLight = new THREE.PointLight(0x9fcffa, 0.62, 12);
ambientIceLight.position.set(0, 1.2, -3.4);
glScene.add(ambientIceLight);

// 软光与雪花精灵纹理
function createSoftParticleTex(rgb = "255,255,255", size = 64) {
  const c = document.createElement("canvas"); c.width = size; c.height = size;
  const g = c.getContext("2d"); const h = size / 2;
  const gr = g.createRadialGradient(h, h, 0, h, h, h);
  gr.addColorStop(0, `rgba(${rgb}, 1)`);
  gr.addColorStop(0.32, `rgba(${rgb}, 0.84)`);
  gr.addColorStop(0.68, `rgba(${rgb}, 0.16)`);
  gr.addColorStop(1, `rgba(${rgb}, 0)`);
  g.fillStyle = gr; g.fillRect(0, 0, size, size);
  return new THREE.CanvasTexture(c);
}
const SNOW_TEX = createSoftParticleTex("242,250,255", 64);
const WARM_GLOW_TEX = createSoftParticleTex("255,220,138", 64);
const ICE_GLOW_TEX = createSoftParticleTex("140,224,255", 128);
const SMOKE_TEX = createSoftParticleTex("218,236,250", 64);

// ================= 2. 电影感冬夜背景：深蓝星空 + GLSL 蓝绿极光 + 柔软雪地 + 接触阴影与轮廓光 =================
const openingEnvGroup = new THREE.Group();
glScene.add(openingEnvGroup);

// A. 深蓝星空细小闪烁星星
const starFieldMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  uniforms: { uTime: { value: 0 } },
  vertexShader: `
    attribute float aSize;
    attribute float aPhase;
    varying float vAlpha;
    uniform float uTime;
    void main() {
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      gl_PointSize = aSize * (220.0 / max(10.0, -mv.z));
      vAlpha = 0.18 + 0.42 * (0.5 + 0.5 * sin(uTime * 0.92 + aPhase));
      gl_Position = projectionMatrix * mv;
    }
  `,
  fragmentShader: `
    varying float vAlpha;
    void main() {
      float d = length(gl_PointCoord - 0.5);
      if (d > 0.5) discard;
      float g = (1.0 - smoothstep(0.04, 0.5, d));
      gl_FragColor = vec4(0.86, 0.96, 1.0, g * vAlpha);
    }
  `
});

(function build3DStarfield() {
  const N = 1050;
  const pos = new Float32Array(N * 3), sz = new Float32Array(N), ph = new Float32Array(N);
  const rand = makeRng(29);
  for (let i = 0; i < N; i++) {
    const u = rand() * 2 - 1, th = rand() * Math.PI * 2;
    const r = 34 + rand() * 26, s = Math.sqrt(1 - u * u);
    pos[i * 3] = Math.cos(th) * s * r;
    pos[i * 3 + 1] = Math.abs(u) * r * 0.88 - 3.5;
    pos[i * 3 + 2] = Math.sin(th) * s * r;
    sz[i] = rand() < 0.12 ? (1.0 + rand() * 0.85) : (0.5 + rand() * 0.55);
    ph[i] = rand() * 6.28;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("aSize", new THREE.BufferAttribute(sz, 1));
  geo.setAttribute("aPhase", new THREE.BufferAttribute(ph, 1));
  glScene.add(new THREE.Points(geo, starFieldMat));
})();

// B. 远处 GLSL 蓝绿色极光帷幕
const auroraMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
  uniforms: { uTime: { value: 0 }, uOpacity: { value: 0.49 }, uPink: { value: 0 } },
  vertexShader: `
    varying vec2 vUv;
    uniform float uTime;
    void main() {
      vUv = uv;
      vec3 p = position;
      p.z += sin(uv.x * 8.5 + uTime * 0.50) * 1.8 + cos(uv.x * 14.0 - uTime * 0.35) * 0.85;
      p.y += sin(uv.x * 4.5 + uTime * 0.28) * 0.65;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
    }
  `,
  fragmentShader: `
    varying vec2 vUv;
    uniform float uTime;
    uniform float uOpacity;
    uniform float uPink;
    void main() {
      float c1 = 0.5 + 0.5 * sin(vUv.x * 36.0 + uTime * 0.22 + sin(vUv.x * 11.0 - uTime * 0.18) * 2.5);
      float c2 = 0.5 + 0.5 * sin(vUv.x * 82.0 - uTime * 0.34);
      float rays = pow(c1 * 0.70 + c2 * 0.30, 2.1);
      float edge = 0.17 + 0.09 * sin(vUv.x * 14.0 + uTime * 0.19) + 0.06 * sin(vUv.x * 27.0);
      float height = vUv.y - edge;
      float vMask = smoothstep(0.0, 0.16, height) * exp(-4.0 * max(0.0, height));
      float hMask = smoothstep(0.0, 0.16, vUv.x) * (1.0 - smoothstep(0.84, 1.0, vUv.x));
      vec3 tealCol = vec3(0.07, 0.59, 0.43);
      vec3 blueCol = vec3(0.09, 0.34, 0.84);
      vec3 col = mix(tealCol, blueCol, pow(vUv.y, 0.72));
      vec3 pinkCol = mix(vec3(1.0, 0.40, 0.70), vec3(0.95, 0.60, 0.93), pow(vUv.y, 0.72));
      col = mix(col, pinkCol, uPink);
      gl_FragColor = vec4(col, (0.22 + 0.78 * rays) * vMask * hMask * uOpacity * 0.65);
    }
  `
});

(function build3DAurora() {
  const m1 = new THREE.Mesh(new THREE.CylinderGeometry(28, 28, 14, 90, 8, true, Math.PI * 0.55, Math.PI * 0.90), auroraMat);
  m1.position.set(0, 7.6, -2.5);
  openingEnvGroup.add(m1);

  const m2 = new THREE.Mesh(new THREE.CylinderGeometry(34, 34, 16, 90, 8, true, Math.PI * 0.68, Math.PI * 0.80), auroraMat);
  m2.position.set(2.5, 9.5, -3.5);
  openingEnvGroup.add(m2);

  const oppositeCurtain = m1.clone();
  oppositeCurtain.rotation.y = Math.PI;
  oppositeCurtain.position.set(1.7, 8.1, 2.5);
  openingEnvGroup.add(oppositeCurtain);
})();

// C. 水晶球下方柔软的 3D 雪地 + 细腻接触阴影 + 球后冰蓝柔和轮廓光
const snowGroundGroup = new THREE.Group();
openingEnvGroup.add(snowGroundGroup);

(function buildOuterSnowGround() {
  const geo = new THREE.PlaneGeometry(52, 52, 72, 72);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i), r = Math.hypot(x, z);
    // 中心水晶球底座周围平整，向外柔和起伏延伸为茫茫冬日雪坡
    const flatCenter = THREE.MathUtils.smoothstep(r, 2.2, 5.5);
    const h = (Math.sin(x * 0.32 + z * 0.25) * 0.42 + Math.cos(x * 0.18 - z * 0.36) * 0.34 + Math.max(0, (r - 10) * 0.08)) * flatCenter;
    pos.setY(i, -2.44 + h);
  }
  geo.computeVertexNormals();

  // 细腻微晶闪雪粗糙度贴图
  const sc = document.createElement("canvas"); sc.width = 256; sc.height = 256;
  const sg = sc.getContext("2d");
  sg.fillStyle = "#b8b8b8"; sg.fillRect(0, 0, 256, 256);
  const rand = makeRng(71);
  for (let i = 0; i < 900; i++) {
    sg.fillStyle = rand() < 0.25 ? "#282828" : "#d8d8d8";
    sg.fillRect(rand() * 256, rand() * 256, 1.5, 1.5);
  }
  const snowRoughTex = new THREE.CanvasTexture(sc);
  snowRoughTex.wrapS = snowRoughTex.wrapT = THREE.RepeatWrapping;
  snowRoughTex.repeat.set(16, 16);

  const groundMesh = new THREE.Mesh(
    geo,
    new THREE.MeshStandardMaterial({
      color: 0x4b6380, roughness: 0.94, roughnessMap: snowRoughTex, metalness: 0.0
    })
  );
  groundMesh.receiveShadow = true;
  snowGroundGroup.add(groundMesh);

  // 球体底座下方真实的柔和接触阴影 (Ambient Occlusion Contact Shadow)
  const aoC = document.createElement("canvas"); aoC.width = 256; aoC.height = 256;
  const ag = aoC.getContext("2d");
  const aoGrad = ag.createRadialGradient(128, 128, 30, 128, 128, 126);
  aoGrad.addColorStop(0.0, "rgba(2, 10, 24, 0.88)");
  aoGrad.addColorStop(0.56, "rgba(4, 16, 36, 0.56)");
  aoGrad.addColorStop(0.82, "rgba(6, 22, 46, 0.16)");
  aoGrad.addColorStop(1.0, "rgba(6, 22, 46, 0)");
  ag.fillStyle = aoGrad; ag.fillRect(0, 0, 256, 256);
  const aoTex = new THREE.CanvasTexture(aoC);
  const contactShadow = new THREE.Mesh(
    new THREE.PlaneGeometry(5.6, 5.6),
    new THREE.MeshBasicMaterial({ map: aoTex, transparent: true, depthWrite: false })
  );
  contactShadow.rotation.x = -Math.PI / 2;
  contactShadow.position.y = -2.41;
  snowGroundGroup.add(contactShadow);

  // 底座周围紧贴雪面的几团轻柔飘雪边
  const driftMat = new THREE.MeshStandardMaterial({ color: 0x58718c, roughness: 0.93 });
  for (let i = 0; i < 7; i++) {
    const a = (i / 7) * Math.PI * 2 + rand() * 0.55;
    const mound = new THREE.Mesh(new THREE.SphereGeometry(0.25 + rand() * 0.26, 16, 12), driftMat);
    mound.scale.set(1.45, 0.17, 1.25);
    mound.position.set(Math.cos(a) * 2.32, -2.45, Math.sin(a) * 2.29);
    snowGroundGroup.add(mound);
  }

  // 水晶球后方极克制的自然月光空气层（去除强烈霓虹蓝光圈）
  const backAura = new THREE.Sprite(new THREE.SpriteMaterial({
    map: ICE_GLOW_TEX, color: 0xaec3d8, transparent: true, opacity: 0.12,
    blending: THREE.AdditiveBlending, depthWrite: false
  }));
  backAura.scale.set(7.2, 7.2, 1);
  backAura.position.set(0, 0.72, -3.2);
  snowGroundGroup.add(backAura);
})();

// ================= 3. 第二套雪花系统：水晶球外部 3D 景深飘雪 =================
const outerSnowCount = isMobileDevice ? 185 : 300;
const outerSnowPos = new Float32Array(outerSnowCount * 3);
const outerSnowSize = new Float32Array(outerSnowCount);
const outerSnowVel = [];

const outerSnowMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  uniforms: { uMap: { value: SNOW_TEX }, uOpacity: { value: 0.34 } },
  vertexShader: `
    attribute float aSize;
    varying float vDepthAlpha;
    varying float vLensBlur;
    void main() {
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      float dist = max(2.2, -mv.z);
      vLensBlur = 1.0 - smoothstep(3.0, 7.5, dist);
      gl_PointSize = clamp(aSize * (128.0 / dist) * (1.0 + vLensBlur), 1.2, 27.0);
      // 极近镜头时柔和微淡呈现浅景深虚化雪片感
      float clearOfGlobe = smoothstep(2.48, 2.70, length(position - vec3(0.0, 0.48, 0.0)));
      vDepthAlpha = smoothstep(1.8, 4.5, dist) * (1.0 - smoothstep(12.0, 32.0, dist)) * clearOfGlobe;
      gl_Position = projectionMatrix * mv;
    }
  `,
  fragmentShader: `
    uniform sampler2D uMap;
    uniform float uOpacity;
    varying float vDepthAlpha;
    varying float vLensBlur;
    void main() {
      vec4 tex = texture2D(uMap, gl_PointCoord);
      if (tex.a < 0.02) discard;
      gl_FragColor = vec4(0.92, 0.97, 1.0, mix(tex.a, tex.a * tex.a * 0.56, vLensBlur) * vDepthAlpha * uOpacity);
    }
  `
});

const outerSnowGeo = new THREE.BufferGeometry();
(function initOuterSnow() {
  const rand = makeRng(707);
  for (let i = 0; i < outerSnowCount; i++) {
    outerSnowPos[i * 3]     = (rand() - 0.5) * 28;
    outerSnowPos[i * 3 + 1] = -2.2 + rand() * 16;
    outerSnowPos[i * 3 + 2] = (rand() - 0.5) * 28; // 包含靠近镜头的近景大雪花
    outerSnowSize[i] = 0.22 + Math.pow(rand(), 1.6) * 0.55;
    outerSnowVel.push({
      vy: 0.24 + rand() * 0.53,
      ph: rand() * 6.28,
      amp: 0.16 + rand() * 0.38,
      freq: 0.36 + rand() * 0.64
    });
  }
  outerSnowGeo.setAttribute("position", new THREE.BufferAttribute(outerSnowPos, 3));
  outerSnowGeo.setAttribute("aSize", new THREE.BufferAttribute(outerSnowSize, 1));
})();
const outerSnowPoints = new THREE.Points(outerSnowGeo, outerSnowMat);
glScene.add(outerSnowPoints);

// ================= 4. 收藏级 3D 圣诞水晶球主体、巴洛克红木底座与内部微缩欧洲村庄（V12 精细升级） =================
const GLOBE_R = 2.48;
const SNOW_BASE_R = GLOBE_R * 0.875;

const globeRoot = new THREE.Group();
globeRoot.position.set(0, 0.48, 0);
glScene.add(globeRoot);

const globeInterior = new THREE.Group();
globeRoot.add(globeInterior);

// 统一分组管理，便于维护与资源释放
const villageGroups = {
  terrain: new THREE.Group(),
  heroTree: new THREE.Group(),
  cottage: new THREE.Group(),
  forest: new THREE.Group(),
  props: new THREE.Group(),
  effects: new THREE.Group()
};
Object.values(villageGroups).forEach(g => globeInterior.add(g));

// 共享基础材质池，避免重复创建

const SHARED_MATS = {
  snow: new THREE.MeshStandardMaterial({
    color: 0xe9eef0,
    roughness: 0.82,
    metalness: 0.01
  }),

  snowSoft: new THREE.MeshStandardMaterial({
    color: 0xd9e4e9,
    roughness: 0.88,
    metalness: 0.01
  }),

  trunkWood: new THREE.MeshStandardMaterial({
    color: 0x493326,
    roughness: 0.9
  }),

  timberDark: new THREE.MeshStandardMaterial({
    color: 0x38271f,
    roughness: 0.88
  }),

  woodWarm: new THREE.MeshStandardMaterial({
    color: 0x72503a,
    roughness: 0.82
  }),

  stoneLight: new THREE.MeshStandardMaterial({
    color: 0x96928a,
    roughness: 0.92
  }),

  stoneDark: new THREE.MeshStandardMaterial({
    color: 0x686d70,
    roughness: 0.94
  }),

  wroughtIron: new THREE.MeshStandardMaterial({
    color: 0x30353a,
    metalness: 0.72,
    roughness: 0.34
  }),

  champagneGold: new THREE.MeshStandardMaterial({
    color: 0xd5bd91,
    metalness: 0.78,
    roughness: 0.26,
    envMap: envTex,
    envMapIntensity: 1.3
  }),

  crimsonRibbon: new THREE.MeshStandardMaterial({
    color: 0x8f2934,
    roughness: 0.42,
    metalness: 0.08
  }),

  icicle: new THREE.MeshPhysicalMaterial({
    color: 0xd7e9ed,
    transparent: true,
    opacity: 0.58,
    roughness: 0.13,
    metalness: 0.02,
    clearcoat: 0.8,
    envMap: envTex,
    envMapIntensity: 1.3
  })
};


let clickGlowPulse = 0.0;
let snowSwirlBoost = 0.0;
let snowEnabled = !reducedMotion;
let lightsEnabled = true;
let globeAutoRotate = !reducedMotion;
function syncAutoRotateBtn() {
  btnAutoRotate.textContent = globeAutoRotate ? "暂停旋转" : "自动旋转";
  btnAutoRotate.classList.toggle("active", globeAutoRotate);
  btnAutoRotate.setAttribute("aria-pressed", String(globeAutoRotate));
}
syncAutoRotateBtn();

// 统一雪地高度采样函数：确保所有建筑、树木、小路、小鹿和长椅自然贴合起伏地形
function getInteriorSnowY(x, z) {
  const r = Math.hypot(x, z);
  const fr = Math.min(1.0, r / SNOW_BASE_R);
  const edgeDrop = Math.pow(fr, 3.0) * 0.24;
  const backHill = Math.max(0, -z / SNOW_BASE_R) * 0.30;
  const leftDrift = Math.exp(-((x + 0.98) * (x + 0.98) + (z + 0.22) * (z + 0.22)) * 1.45) * 0.095;
  const rightDrift = Math.exp(-((x - 1.18) * (x - 1.18) + (z - 0.32) * (z - 0.32)) * 1.65) * 0.082;
  const frontSoftMound = Math.exp(-((x + 0.05) * (x + 0.05) + (z - 1.15) * (z - 1.15)) * 2.1) * 0.045;
  const pathCenterX = 0.36 - Math.sin((z + 0.15) * 1.45) * 0.48;
  const pathDip = -Math.exp(-Math.pow(x - pathCenterX, 2) * 6.8) * 0.048 * (1.0 - fr * 0.45) * (z > -0.15 ? 1.0 : 0.15);
  const microWave = Math.sin(x * 2.5 + z * 1.9) * 0.036 + Math.cos(x * 4.1 - z * 3.0) * 0.017;
  return -1.24 + backHill + leftDrift + rightDrift + frontSoftMound + pathDip + microWave - edgeDrop;
}

// ---- 任务四：自然起伏雪地地形 + 冷暖局部着色 + 细腻冰晶闪烁 + 内部焦散光 ----
let snowSparkleMat = null;
let causticsMat = null;

(function buildInteriorSnowTerrain() {
  // 贴合球底的厚实雪碗
  const bowl = new THREE.SphereGeometry(GLOBE_R * 0.942, 48, 22, 0, Math.PI * 2, Math.PI * 0.67, Math.PI * 0.33);
  const bp = bowl.attributes.position;
  for (let i = 0; i < bp.count; i++) if (bp.getY(i) > -1.35) bp.setY(i, -1.33);
  bowl.computeVertexNormals();
  villageGroups.terrain.add(new THREE.Mesh(bowl, SHARED_MATS.snowSoft));

  // 高细分程序化起伏地形网格 + 局部冷蓝阴影与暖光反射顶点色
  const segR = 32, segA = 72;
  const verts = [], uvs = [], cols = [], indices = [];
  const tmpCol = new THREE.Color();

  function pushTerrainVert(x, z) {
    const y = getInteriorSnowY(x, z);
    verts.push(x, y, z);
    uvs.push(0.5 + x / (2 * SNOW_BASE_R), 0.5 + z / (2 * SNOW_BASE_R));

    // 默认清冷雪白，边缘和凹谷带微弱冰蓝反射，木屋与双路灯附近带暖黄回弹
    tmpCol.setRGB(0.93, 0.97, 1.0);
    const coolShade = THREE.MathUtils.clamp((-1.20 - y) * 1.1 + (Math.hypot(x, z) / SNOW_BASE_R) * 0.14, 0, 0.25);
    tmpCol.lerp(new THREE.Color(0x9ec9f2), coolShade);

    const dHouse = Math.hypot(x - 0.64, z - 0.24);
    const dLamp1 = Math.hypot(x - 0.24, z - 0.54);
    const dLamp2 = Math.hypot(x + 1.12, z - 0.62);
    const warmBounce =
      Math.exp(-dHouse * dHouse * 2.2) * 0.28 +
      Math.exp(-dLamp1 * dLamp1 * 3.8) * 0.22 +
      Math.exp(-dLamp2 * dLamp2 * 3.8) * 0.20;
    tmpCol.lerp(new THREE.Color(0xffe1a6), Math.min(0.42, warmBounce));
    cols.push(tmpCol.r, tmpCol.g, tmpCol.b);
  }

  pushTerrainVert(0, 0);
  for (let ir = 1; ir <= segR; ir++) {
    const rad = (ir / segR) * SNOW_BASE_R;
    for (let ia = 0; ia < segA; ia++) {
      const a = (ia / segA) * Math.PI * 2;
      pushTerrainVert(Math.cos(a) * rad, Math.sin(a) * rad);
    }
  }
  for (let ia = 0; ia < segA; ia++) indices.push(0, 1 + ((ia + 1) % segA), 1 + ia);
  for (let ir = 1; ir < segR; ir++) {
    const r0 = 1 + (ir - 1) * segA, r1 = 1 + ir * segA;
    for (let ia = 0; ia < segA; ia++) {
      const n = (ia + 1) % segA;
      indices.push(r0 + ia, r0 + n, r1 + n, r0 + ia, r1 + n, r1 + ia);
    }
  }

  const tGeo = new THREE.BufferGeometry();
  tGeo.setAttribute("position", new THREE.Float32BufferAttribute(verts, 3));
  tGeo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  tGeo.setAttribute("color", new THREE.Float32BufferAttribute(cols, 3));
  tGeo.setIndex(indices);
  tGeo.computeVertexNormals();

  // 细腻微颗粒粗糙度贴图
  const rc = document.createElement("canvas"); rc.width = 256; rc.height = 256;
  const rg = rc.getContext("2d");
  rg.fillStyle = "#b4b4b4"; rg.fillRect(0, 0, 256, 256);
  const randR = makeRng(812);
  for (let i = 0; i < 650; i++) {
    rg.fillStyle = randR() < 0.22 ? "#323232" : "#d6d6d6";
    rg.fillRect(randR() * 256, randR() * 256, 1.5, 1.5);
  }
  const snowRoughTex = new THREE.CanvasTexture(rc);
  snowRoughTex.wrapS = snowRoughTex.wrapT = THREE.RepeatWrapping;
  snowRoughTex.repeat.set(5, 5);

  const terrainMesh = new THREE.Mesh(
    tGeo,
    new THREE.MeshStandardMaterial({
      vertexColors: true, roughness: 0.72, roughnessMap: snowRoughTex, metalness: 0.04, envMap: envTex, envMapIntensity: 0.85
    })
  );
  terrainMesh.receiveShadow = true;
  villageGroups.terrain.add(terrainMesh);

  // 少量柔圆雪丘与地面微晶粒（克制数量，避免噪点感）
  const rand = makeRng(904);
  const driftGeo = new THREE.SphereGeometry(0.24, 12, 10);
  const driftInst = new THREE.InstancedMesh(driftGeo, SHARED_MATS.snow, 16);
  const dummy = new THREE.Object3D();
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2 + (rand() - 0.5) * 0.25;
    const rad = 1.48 + rand() * 0.42;
    const dx = Math.cos(a) * rad, dz = Math.sin(a) * rad;
    dummy.position.set(dx, getInteriorSnowY(dx, dz) - 0.02, dz);
    dummy.scale.set(1.3 + rand() * 0.7, 0.24 + rand() * 0.12, 1.1 + rand() * 0.6);
    dummy.rotation.y = rand() * Math.PI;
    dummy.updateMatrix();
    driftInst.setMatrixAt(i, dummy.matrix);
  }
  driftInst.instanceMatrix.needsUpdate = true;
  driftInst.receiveShadow = true;
  villageGroups.terrain.add(driftInst);

  // 稀疏细腻的闪烁冰晶（仅 95 颗，角度触发微闪，不铺满噪点）
  const sparkleN = 95;
  const spPos = new Float32Array(sparkleN * 3);
  const spPhase = new Float32Array(sparkleN);
  const spSize = new Float32Array(sparkleN);
  for (let i = 0; i < sparkleN; i++) {
    const a = rand() * Math.PI * 2;
    const rad = Math.sqrt(rand()) * (SNOW_BASE_R * 0.92);
    const sx = Math.cos(a) * rad, sz = Math.sin(a) * rad;
    spPos[i * 3] = sx;
    spPos[i * 3 + 1] = getInteriorSnowY(sx, sz) + 0.015;
    spPos[i * 3 + 2] = sz;
    spPhase[i] = rand() * 6.28;
    spSize[i] = 1.8 + rand() * 2.2;
  }
  const spGeo = new THREE.BufferGeometry();
  spGeo.setAttribute("position", new THREE.BufferAttribute(spPos, 3));
  spGeo.setAttribute("aPhase", new THREE.BufferAttribute(spPhase, 1));
  spGeo.setAttribute("aSize", new THREE.BufferAttribute(spSize, 1));
  snowSparkleMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 } },
    vertexShader: `
      attribute float aPhase; attribute float aSize;
      varying float vGlint;
      uniform float uTime;
      void main() {
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        float angleHash = sin(mv.x * 3.1 + mv.z * 2.4 + aPhase + uTime * 1.4);
        vGlint = pow(max(0.0, angleHash), 9.0);
        gl_PointSize = clamp(aSize * (56.0 / max(2.5, -mv.z)), 1.2, 6.0);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      varying float vGlint;
      void main() {
        vec2 p = gl_PointCoord - 0.5;
        float star = max(0.0, 1.0 - length(p) * 2.4) + max(0.0, 0.22 - abs(p.x)) * max(0.0, 0.5 - abs(p.y)) * 3.5;
        if (star < 0.05 || vGlint < 0.04) discard;
        vec3 col = mix(vec3(0.72, 0.92, 1.0), vec3(1.0, 1.0, 1.0), vGlint);
        gl_FragColor = vec4(col, min(0.85, star * vGlint));
      }
    `
  });
  villageGroups.terrain.add(new THREE.Points(spGeo, snowSparkleMat));

  // 玻璃内部焦散光投射层（柔和贴合雪面微动）
  const causticsGeo = tGeo.clone();
  causticsMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 } },
    vertexShader: `
      varying vec3 vPos;
      void main() {
        vPos = position;
        vec3 p = position + vec3(0.0, 0.012, 0.0);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
      }
    `,
    fragmentShader: `
      varying vec3 vPos;
      uniform float uTime;
      void main() {
        float r = length(vPos.xz) / ${SNOW_BASE_R.toFixed(3)};
        float ringMask = smoothstep(0.22, 0.72, r) * smoothstep(1.0, 0.80, r);
        float w1 = sin(vPos.x * 5.2 + vPos.z * 3.8 + uTime * 0.65);
        float w2 = cos(vPos.x * 4.1 - vPos.z * 5.7 - uTime * 0.50);
        float caust = pow(0.5 + 0.5 * (w1 * w2), 5.0);
        gl_FragColor = vec4(0.86, 0.91, 0.96, caust * ringMask * 0.06);
      }
    `
  });
  villageGroups.terrain.add(new THREE.Mesh(causticsGeo, causticsMat));
})();

// ---- 任务一：完全立体化 3D 圣诞树（独立木枝 + 多色渐变松针 InstancedMesh + 变厚积雪 + 红丝带 + 金灯带 + 3D 金属球 + 立体顶星） ----
const treeFairyBulbs = [];
const treeLightHalos = [];
let treeStarMesh = null;
let treeStarHalo = null;
let treePointLight = null;
let fairyWireMat = null;

// 构建共享的针叶簇几何体（由三片交叉尖针组成，侧面与俯视均具立体蓬松感）
function createNeedleSprigGeo() {
  const geo = new THREE.ConeGeometry(0.16, 0.56, 5, 1);
  geo.rotateX(Math.PI * 0.5);
  geo.translate(0, 0, 0.24);
  return geo;
}
const SHARED_NEEDLE_GEO = createNeedleSprigGeo();
const SHARED_BRANCH_GEO = new THREE.CylinderGeometry(0.012, 0.032, 1.0, 5);
SHARED_BRANCH_GEO.rotateX(Math.PI * 0.5);
SHARED_BRANCH_GEO.translate(0, 0, 0.5);
const SHARED_SNOW_PAD_GEO = new THREE.DodecahedronGeometry(0.16, 1);
const SHARED_NEEDLE_MAT = new THREE.MeshStandardMaterial({
  color: 0xffffff, roughness: 0.82, metalness: 0.04, flatShading: true
});

function buildLush3DPineTree(parentGroup, x, z, scaleH, scaleR, isHero, seed) {
  const tree = new THREE.Group();
  const baseY = getInteriorSnowY(x, z) - 0.03;
  tree.position.set(x, baseY, z);
  const rand = makeRng(seed);

  // 真实木质树干
  const trunkH = (isHero ? 1.85 : 1.35) * scaleH;
  const trunk = new THREE.Mesh(
    new THREE.CylinderGeometry(0.025 * scaleR, 0.11 * scaleR, trunkH, 10),
    SHARED_MATS.trunkWood
  );
  trunk.position.y = trunkH * 0.5;
  trunk.castShadow = isHero;
  tree.add(trunk);

  const branchMatrices = [];
  const needleMatrices = [];
  const needleColors = [];
  const snowMatrices = [];
  const dummy = new THREE.Object3D();
  const cDeep = new THREE.Color(0x0a2b1d);   // 深绿
  const cInk  = new THREE.Color(0x10412a);   // 墨绿
  const cTeal = new THREE.Color(0x18574e);   // 少量蓝绿
  const tmpC  = new THREE.Color();

  const tiers = isHero ? 12 : 7;
  for (let t = 0; t < tiers; t++) {
    const f = t / (tiers - 1);
    const tierY = (0.26 + Math.pow(f, 0.96) * 1.84) * scaleH;
    const tierR = (0.88 - Math.pow(f, 0.90) * 0.75) * scaleR;
    const branchCount = Math.max(5, Math.round((isHero ? 11 : 7) - f * (isHero ? 5 : 3)));

    for (let b = 0; b < branchCount; b++) {
      const ang = (b / branchCount) * Math.PI * 2 + t * 0.67 + (rand() - 0.5) * 0.28;
      const bLen = tierR * (0.80 + rand() * 0.34);
      const droop = 0.18 + (1.0 - f) * 0.22 + (rand() - 0.5) * 0.10; // 下垂弯曲角度差异
      const thick = (0.65 + (1.0 - f) * 0.85) * scaleR * (0.85 + rand() * 0.3);

      // 主木质树枝
      if (isHero || b % 2 === 0) {
        dummy.position.set(0, tierY, 0);
        dummy.rotation.set(droop, ang, 0);
        dummy.scale.set(thick, thick, bLen * 0.88);
        dummy.updateMatrix();
        branchMatrices.push(dummy.matrix.clone());
      }

      // 沿单根树枝分节生长多簇独立 3D 松针（带弯曲弧度、左右侧叉与不规则分布）
      const segs = isHero ? 4 : 2;
      for (let s = 0; s < segs; s++) {
        const sf = (s + 0.45) / segs;
        const dist = bLen * sf;
        // 向下微弯的自然抛物线枝形
        const bendDrop = Math.pow(sf, 1.65) * bLen * (0.26 + (1 - f) * 0.12);
        const cx = Math.sin(ang) * dist;
        const cz = Math.cos(ang) * dist;
        const cy = tierY - bendDrop + (rand() - 0.5) * 0.024;

        const sprays = isHero ? 3 : 2;
        for (let k = 0; k < sprays; k++) {
          const fan = (k - (sprays - 1) * 0.5) * (0.48 + rand() * 0.18);
          const nAng = ang + fan;
          dummy.position.set(cx, cy, cz);
          dummy.rotation.set(droop * 0.7 + (rand() - 0.5) * 0.32, nAng, (rand() - 0.5) * 0.45);
          const nScale = (0.46 + (1 - f) * 0.44) * (1.05 - sf * 0.30) * scaleR * (0.82 + rand() * 0.36);
          dummy.scale.set(nScale * 1.12, nScale * 0.72, nScale * 1.18);
          dummy.updateMatrix();
          needleMatrices.push(dummy.matrix.clone());

          // 内暗深绿、中段墨绿、外端少量蓝绿渐变
          const roll = rand();
          if (sf > 0.65 && roll < 0.32) tmpC.copy(cInk).lerp(cTeal, 0.45 + rand() * 0.45);
          else tmpC.copy(cDeep).lerp(cInk, sf * 0.7 + rand() * 0.3);
          tmpC.multiplyScalar(0.84 + f * 0.24 + sf * 0.14);
          needleColors.push(tmpC.clone());
        }

        // 每层树枝顶部的自然积雪（厚薄与边缘细节随位置变化）
        if (sf > 0.36 && (isHero ? rand() < 0.78 : rand() < 0.58)) {
          const snowThick = (0.16 + (1 - sf * 0.45) * 0.16 + rand() * 0.08) * scaleR;
          const snowWide  = (0.46 + (1 - f) * 0.32) * (1.05 - sf * 0.25) * scaleR * (0.78 + rand() * 0.38);
          dummy.position.set(cx * 1.03, cy + 0.042 * scaleH + snowThick * 0.14, cz * 1.03);
          dummy.rotation.set(droop * 0.55, ang + (rand() - 0.5) * 0.3, (rand() - 0.5) * 0.2);
          dummy.scale.set(snowWide, snowThick, snowWide * (1.05 + rand() * 0.35));
          dummy.updateMatrix();
          snowMatrices.push(dummy.matrix.clone());
        }
      }
    }
  }

  if (branchMatrices.length > 0) {
    const brMesh = new THREE.InstancedMesh(SHARED_BRANCH_GEO, SHARED_MATS.trunkWood, branchMatrices.length);
    branchMatrices.forEach((m, i) => brMesh.setMatrixAt(i, m));
    brMesh.instanceMatrix.needsUpdate = true;
    tree.add(brMesh);
  }

  const needleMesh = new THREE.InstancedMesh(SHARED_NEEDLE_GEO, SHARED_NEEDLE_MAT, needleMatrices.length);
  for (let i = 0; i < needleMatrices.length; i++) {
    needleMesh.setMatrixAt(i, needleMatrices[i]);
    needleMesh.setColorAt(i, needleColors[i]);
  }
  needleMesh.instanceMatrix.needsUpdate = true;
  if (needleMesh.instanceColor) needleMesh.instanceColor.needsUpdate = true;
  needleMesh.castShadow = isHero;
  needleMesh.receiveShadow = true;
  tree.add(needleMesh);

  if (snowMatrices.length > 0) {
    const snowInst = new THREE.InstancedMesh(SHARED_SNOW_PAD_GEO, SHARED_MATS.snow, snowMatrices.length);
    snowMatrices.forEach((m, i) => snowInst.setMatrixAt(i, m));
    snowInst.instanceMatrix.needsUpdate = true;
    snowInst.receiveShadow = true;
    tree.add(snowInst);
  }

  // 树顶收尖枝簇
  const crown = new THREE.Mesh(
    new THREE.ConeGeometry(0.11 * scaleR, 0.34 * scaleH, 7),
    new THREE.MeshStandardMaterial({ color: 0x134a36, roughness: 0.82, flatShading: true })
  );
  crown.position.y = 2.18 * scaleH;
  tree.add(crown);

  if (isHero) {
    // 1. 香槟金色螺旋灯带
    const spiralPts = [];
    const spiralTurns = 6.2;
    for (let i = 0; i <= 150; i++) {
      const f = i / 150;
      const a = f * Math.PI * 2 * spiralTurns;
      const r = (0.87 - Math.pow(f, 0.90) * 0.76) * scaleR * 1.02;
      spiralPts.push(new THREE.Vector3(Math.cos(a) * r, (0.28 + f * 1.84) * scaleH, Math.sin(a) * r));
    }
    const spiralCurve = new THREE.CatmullRomCurve3(spiralPts);
    fairyWireMat = new THREE.MeshStandardMaterial({
      color: 0xf4cf78, emissive: 0xffc24d, emissiveIntensity: 0.78,
      metalness: 0.74, roughness: 0.24
    });
    tree.add(new THREE.Mesh(new THREE.TubeGeometry(spiralCurve, 150, 0.009, 5, false), fairyWireMat));

    // 2. 红色螺旋丝带（与金灯带错相环绕）
    const ribPts = [];
    const ribTurns = 4.6;
    for (let i = 0; i <= 130; i++) {
      const f = i / 130;
      const a = f * Math.PI * 2 * ribTurns + Math.PI * 0.75;
      const r = (0.86 - Math.pow(f, 0.90) * 0.74) * scaleR * 1.03;
      const wave = Math.sin(f * Math.PI * 16) * 0.025;
      ribPts.push(new THREE.Vector3(Math.cos(a) * r, (0.30 + f * 1.76) * scaleH + wave, Math.sin(a) * r));
    }
    const ribCurve = new THREE.CatmullRomCurve3(ribPts);
    const ribGeo = new THREE.TubeGeometry(ribCurve, 130, 0.018, 4, false);
    ribGeo.scale(1, 1.0, 1);
    tree.add(new THREE.Mesh(ribGeo, SHARED_MATS.crimsonRibbon));

    // 3. 沿灯带分布的 58 颗暖光小型发光灯泡 + 柔和辉晕
    const bulbGeo = new THREE.SphereGeometry(0.026, 8, 8);
    for (let i = 0; i < 58; i++) {
      const pt = spiralCurve.getPoint(i / 57);
      const bMat = new THREE.MeshStandardMaterial({
        color: 0xfff4d2, emissive: 0xffc656, emissiveIntensity: 2.0, roughness: 0.16
      });
      const bulb = new THREE.Mesh(bulbGeo, bMat);
      bulb.position.copy(pt);
      tree.add(bulb);
      treeFairyBulbs.push({ mat: bMat, phase: rand() * 6.28, speed: 1.7 + rand() * 2.5 });

      if (i % 3 === 0) {
        const spMat = new THREE.SpriteMaterial({
          map: WARM_GLOW_TEX, color: 0xffd57c, transparent: true, opacity: 0.46,
          blending: THREE.AdditiveBlending, depthWrite: false
        });
        const halo = new THREE.Sprite(spMat);
        halo.scale.set(0.22, 0.22, 1);
        halo.position.copy(pt);
        tree.add(halo);
        treeLightHalos.push({ mat: spMat, phase: rand() * 6.28, speed: 1.7 + rand() * 2.4 });
      }
    }

    // 4. 真正的 3D 金属圣诞装饰球（保留酒红、香槟金、银白配色，带顶部金属挂扣）
    const orbPalette = [
      new THREE.MeshStandardMaterial({ color: 0xc51b2c, metalness: 0.82, roughness: 0.14, envMap: envTex, envMapIntensity: 2.1 }),
      new THREE.MeshStandardMaterial({ color: 0xefc770, metalness: 0.92, roughness: 0.13, envMap: envTex, envMapIntensity: 2.2 }),
      new THREE.MeshStandardMaterial({ color: 0xe8f1f8, metalness: 0.94, roughness: 0.12, envMap: envTex, envMapIntensity: 2.2 })
    ];
    const orbGeo = new THREE.SphereGeometry(0.058, 16, 14);
    const capGeo = new THREE.CylinderGeometry(0.015, 0.018, 0.020, 8);
    for (let i = 0; i < 42; i++) {
      const f = 0.06 + (i / 42) * 0.82;
      const a = i * 2.39996 + 0.35;
      const r = (0.85 - Math.pow(f, 0.90) * 0.73) * scaleR * (0.93 + rand() * 0.12);
      const sc = 0.78 + rand() * 0.38;
      const ox = Math.cos(a) * r, oy = (0.30 + f * 1.80) * scaleH, oz = Math.sin(a) * r;
      const orb = new THREE.Mesh(orbGeo, orbPalette[i % orbPalette.length]);
      orb.position.set(ox, oy, oz);
      orb.scale.setScalar(sc);
      tree.add(orb);

      const cap = new THREE.Mesh(capGeo, SHARED_MATS.champagneGold);
      cap.position.set(ox, oy + 0.056 * sc, oz);
      tree.add(cap);
    }

    // 5. 树顶真正的立体金色五角星
    const starShape = new THREE.Shape();
    for (let i = 0; i < 10; i++) {
      const a = Math.PI / 2 + (i * Math.PI) / 5;
      const sr = i % 2 === 0 ? 0.21 : 0.086;
      if (i === 0) starShape.moveTo(Math.cos(a) * sr, Math.sin(a) * sr);
      else starShape.lineTo(Math.cos(a) * sr, Math.sin(a) * sr);
    }
    starShape.closePath();
    const starGeo = new THREE.ExtrudeGeometry(starShape, {
      depth: 0.052, bevelEnabled: true, bevelSize: 0.020, bevelThickness: 0.022, bevelSegments: 2
    });
    starGeo.center();
    treeStarMesh = new THREE.Mesh(
      starGeo,
      new THREE.MeshStandardMaterial({
        color: 0xffe484, emissive: 0xffb83c, emissiveIntensity: 1.75,
        metalness: 0.85, roughness: 0.16, envMap: envTex, envMapIntensity: 2.2
      })
    );
    const starY = 2.40 * scaleH;
    treeStarMesh.position.y = starY;
    tree.add(treeStarMesh);

    treeStarHalo = new THREE.Sprite(new THREE.SpriteMaterial({
      map: WARM_GLOW_TEX, color: 0xffdd82, transparent: true, opacity: 0.80,
      blending: THREE.AdditiveBlending, depthWrite: false
    }));
    treeStarHalo.scale.set(0.86, 0.86, 1);
    treeStarHalo.position.y = starY;
    tree.add(treeStarHalo);

    treePointLight = new THREE.PointLight(0xffcb6c, 1.45, 4.2);
    treePointLight.position.set(0, 1.50 * scaleH, 0.32);
    tree.add(treePointLight);
  }

  parentGroup.add(tree);
  return tree;
}

// 中央偏左主圣诞树
buildLush3DPineTree(villageGroups.heroTree, -0.58, -0.14, 1.15, 0.88, true, 101);

// ---- 任务二：阿尔卑斯山圣诞小屋升级（全 3D 石砌基座、木梁框架、多层人字积雪屋顶、屋檐冰柱、立体门环蝴蝶结、石板台阶与暖窗） ----
const cottageWindowMats = [];
const cottageLights = [];
const chimneyOriginLocal = new THREE.Vector3();

(function buildAlpineChristmasCottage() {
  const house = new THREE.Group();
  const hx = 0.84, hz = -0.08;
  house.position.set(hx, getInteriorSnowY(hx, hz) - 0.02, hz);
  house.rotation.y = -0.48;

  const plasterMat = new THREE.MeshStandardMaterial({ color: 0xd8cab8, roughness: 0.86 });
  const w = 0.94, h = 0.62, d = 0.78;
  const gH = w * 0.56;

  // 1. 墙体主体 + 独立 3D 石砌基座与墙角砌石
  const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), plasterMat);
  body.position.y = h / 2;
  body.castShadow = true; body.receiveShadow = true;
  house.add(body);

  const stonePlinth = new THREE.Mesh(new THREE.BoxGeometry(w + 0.04, 0.21, d + 0.04), SHARED_MATS.stoneDark);
  stonePlinth.position.y = 0.105;
  house.add(stonePlinth);

  // 程序化立体砌石块（四面围合 + 四角交错石柱）
  const rand = makeRng(441);
  const stoneBlockGeo = new THREE.BoxGeometry(0.11, 0.062, 0.04);
  const stoneTransforms = [];
  const dummy = new THREE.Object3D();
  for (let row = 0; row < 3; row++) {
    const sy = 0.042 + row * 0.066;
    const off = (row % 2) * 0.055;
    for (let sx = -w * 0.45 + off; sx <= w * 0.45; sx += 0.12) {
      [-1, 1].forEach(side => {
        if (side === 1 && Math.abs(sx) < 0.14) return; // 留出正门位置
        dummy.position.set(sx, sy, side * (d / 2 + 0.018));
        dummy.rotation.set(0, 0, (rand() - 0.5) * 0.04);
        dummy.scale.set(0.9 + rand() * 0.22, 0.9 + rand() * 0.15, 0.8 + rand() * 0.5);
        dummy.updateMatrix();
        stoneTransforms.push(dummy.matrix.clone());
      });
    }
    for (let sz = -d * 0.44 + off; sz <= d * 0.44; sz += 0.12) {
      [-1, 1].forEach(side => {
        dummy.position.set(side * (w / 2 + 0.018), sy, sz);
        dummy.rotation.set(0, Math.PI / 2, (rand() - 0.5) * 0.04);
        dummy.scale.set(0.9 + rand() * 0.22, 0.9 + rand() * 0.15, 0.8 + rand() * 0.5);
        dummy.updateMatrix();
        stoneTransforms.push(dummy.matrix.clone());
      });
    }
  }
  const stoneInst = new THREE.InstancedMesh(stoneBlockGeo, SHARED_MATS.stoneLight, stoneTransforms.length);
  stoneTransforms.forEach((m, i) => stoneInst.setMatrixAt(i, m));
  stoneInst.instanceMatrix.needsUpdate = true;
  house.add(stoneInst);

  // 2. 独立 3D 阿尔卑斯半木构梁柱（立柱、横梁、斜撑）
  const beamT = 0.042;
  [[-w / 2, -d / 2], [w / 2, -d / 2], [-w / 2, d / 2], [w / 2, d / 2]].forEach(([bx, bz]) => {
    const post = new THREE.Mesh(new THREE.BoxGeometry(beamT, h + 0.02, beamT), SHARED_MATS.timberDark);
    post.position.set(bx, h / 2, bz);
    house.add(post);
  });
  [0.22, h - 0.01].forEach(by => {
    const fb = new THREE.Mesh(new THREE.BoxGeometry(w + 0.04, beamT, beamT), SHARED_MATS.timberDark);
    fb.position.set(0, by, d / 2 + 0.005); house.add(fb);
    const bb = fb.clone(); bb.position.z = -d / 2 - 0.005; house.add(bb);
    const lb = new THREE.Mesh(new THREE.BoxGeometry(beamT, beamT, d + 0.04), SHARED_MATS.timberDark);
    lb.position.set(-w / 2 - 0.005, by, 0); house.add(lb);
    const rb = lb.clone(); rb.position.x = w / 2 + 0.005; house.add(rb);
  });
  // 正面斜撑木梁
  [-1, 1].forEach(s => {
    const brace = new THREE.Mesh(new THREE.BoxGeometry(0.030, 0.36, 0.032), SHARED_MATS.timberDark);
    brace.position.set(s * (w * 0.35), 0.42, d / 2 + 0.012);
    brace.rotation.z = s * 0.62;
    house.add(brace);
  });

  // 山墙三角体 + 阁楼木梁
  const gableShape = new THREE.Shape();
  gableShape.moveTo(-w / 2, 0); gableShape.lineTo(0, gH); gableShape.lineTo(w / 2, 0); gableShape.closePath();
  const gable = new THREE.Mesh(new THREE.ExtrudeGeometry(gableShape, { depth: d, bevelEnabled: false }), plasterMat);
  gable.position.set(0, h, -d / 2);
  house.add(gable);

  // 3. 多层人字形积雪屋顶（主坡顶 + 正面门廊小人字坡顶）
  const slopeLen = Math.hypot(w * 0.56, gH) + 0.18;
  const slopeAng = Math.atan2(gH, w * 0.5);
  const roofD = d + 0.30;
  [-1, 1].forEach(side => {
    const eaves = new THREE.Mesh(new THREE.BoxGeometry(slopeLen, 0.048, roofD), SHARED_MATS.timberDark);
    eaves.position.set(side * (w * 0.27), h + gH * 0.50, 0);
    eaves.rotation.z = -side * slopeAng;
    eaves.castShadow = true;
    house.add(eaves);

    const snowRoof = new THREE.Mesh(new THREE.BoxGeometry(slopeLen + 0.05, 0.125, roofD + 0.06), SHARED_MATS.snow);
    snowRoof.position.set(side * (w * 0.28), h + gH * 0.50 + 0.082, 0);
    snowRoof.rotation.z = -side * slopeAng;
    snowRoof.receiveShadow = true;
    house.add(snowRoof);

    // 屋檐波浪形挂雪边
    for (let k = 0; k < 5; k++) {
      const sz = -roofD * 0.42 + (k / 4) * roofD * 0.84;
      const lip = new THREE.Mesh(new THREE.SphereGeometry(0.058 + (k % 2) * 0.015, 8, 6), SHARED_MATS.snow);
      lip.scale.set(0.85, 0.55, 1.35);
      lip.position.set(side * (w * 0.59), h - 0.01, sz);
      house.add(lip);
    }
  });
  const ridge = new THREE.Mesh(new THREE.CylinderGeometry(0.078, 0.078, roofD + 0.06, 12), SHARED_MATS.snow);
  ridge.rotation.x = Math.PI / 2; ridge.position.set(0, h + gH + 0.055, 0);
  house.add(ridge);

  // 第二层小人字门廊顶（带两根前支撑木柱）
  const porchZ = d / 2 + 0.14;
  [-0.17, 0.17].forEach(px => {
    const pCol = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.022, 0.38, 8), SHARED_MATS.timberDark);
    pCol.position.set(px, 0.22, porchZ + 0.08);
    house.add(pCol);
  });
  [-1, 1].forEach(side => {
    const pWood = new THREE.Mesh(new THREE.BoxGeometry(0.27, 0.03, 0.28), SHARED_MATS.timberDark);
    pWood.position.set(side * 0.10, 0.47, porchZ);
    pWood.rotation.z = -side * 0.52;
    house.add(pWood);
    const pSnow = new THREE.Mesh(new THREE.BoxGeometry(0.29, 0.065, 0.30), SHARED_MATS.snow);
    pSnow.position.set(side * 0.105, 0.51, porchZ);
    pSnow.rotation.z = -side * 0.52;
    house.add(pSnow);
  });

  // 4. 屋檐冰柱（InstancedMesh 透明冰棱沿左右及前后屋檐自然垂挂）
  const icicleGeo = new THREE.ConeGeometry(0.014, 0.12, 6);
  icicleGeo.rotateX(Math.PI);
  const icicleMatList = [];
  [-1, 1].forEach(side => {
    for (let i = 0; i < 11; i++) {
      const iz = -roofD * 0.45 + (i / 10) * roofD * 0.90;
      const lenSc = 0.55 + rand() * 0.95;
      dummy.position.set(side * (w * 0.59), h - 0.055 - lenSc * 0.03, iz);
      dummy.rotation.set(0, rand() * 3, 0);
      dummy.scale.set(0.8 + rand() * 0.4, lenSc, 0.8 + rand() * 0.4);
      dummy.updateMatrix();
      icicleMatList.push(dummy.matrix.clone());
    }
  });
  const icicleInst = new THREE.InstancedMesh(icicleGeo, SHARED_MATS.icicle, icicleMatList.length);
  icicleMatList.forEach((m, i) => icicleInst.setMatrixAt(i, m));
  icicleInst.instanceMatrix.needsUpdate = true;
  house.add(icicleInst);

  // 5. 立体砌石烟囱 + 顶部石帽与雪冠
  const chimX = w * 0.24, chimY = h + gH * 0.78, chimZ = -d * 0.14;
  const chim = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.52, 0.18), SHARED_MATS.stoneDark);
  chim.position.set(chimX, chimY, chimZ);
  house.add(chim);
  const chimCap = new THREE.Mesh(new THREE.BoxGeometry(0.23, 0.045, 0.23), SHARED_MATS.stoneLight);
  chimCap.position.set(chimX, chimY + 0.26, chimZ);
  house.add(chimCap);
  const chimSnow = new THREE.Mesh(new THREE.SphereGeometry(0.12, 10, 8), SHARED_MATS.snow);
  chimSnow.scale.set(1.16, 0.46, 1.16);
  chimSnow.position.set(chimX, chimY + 0.30, chimZ);
  house.add(chimSnow);

  house.updateMatrix();
  chimneyOriginLocal.set(chimX, chimY + 0.34, chimZ).applyMatrix4(house.matrix);

  // 6. 暖黄色窗户光源 + 立体木窗框、十字窗棂与外开百叶窗
  const winGlowMat = new THREE.MeshStandardMaterial({
    color: 0xce6b25, emissive: 0xff8b25, emissiveIntensity: 1.86, roughness: 0.29
  });
  cottageWindowMats.push(winGlowMat);

  function addAlpineWindow(wx, wy, wz, ww, wh, rotY = 0, withShutters = true) {
    const wg = new THREE.Group();
    wg.position.set(wx, wy, wz); wg.rotation.y = rotY;
    wg.add(new THREE.Mesh(new THREE.PlaneGeometry(ww, wh), winGlowMat));
    const fw = 0.024, fd = 0.040;
    const tb = new THREE.Mesh(new THREE.BoxGeometry(ww + fw * 2.2, fw, fd), SHARED_MATS.timberDark); tb.position.y = wh / 2; wg.add(tb);
    const sill = new THREE.Mesh(new THREE.BoxGeometry(ww + fw * 2.8, fw * 1.1, fd * 1.6), SHARED_MATS.timberDark); sill.position.y = -wh / 2; wg.add(sill);
    const sillSnow = new THREE.Mesh(new THREE.BoxGeometry(ww + fw * 2.4, 0.022, fd * 1.4), SHARED_MATS.snow); sillSnow.position.set(0, -wh / 2 + 0.016, 0.008); wg.add(sillSnow);
    const lb = new THREE.Mesh(new THREE.BoxGeometry(fw, wh, fd), SHARED_MATS.timberDark); lb.position.x = -ww / 2; wg.add(lb);
    const rb = new THREE.Mesh(new THREE.BoxGeometry(fw, wh, fd), SHARED_MATS.timberDark); rb.position.x = ww / 2; wg.add(rb);
    wg.add(new THREE.Mesh(new THREE.BoxGeometry(fw * 0.65, wh, fd * 0.72), SHARED_MATS.timberDark));
    wg.add(new THREE.Mesh(new THREE.BoxGeometry(ww, fw * 0.65, fd * 0.72), SHARED_MATS.timberDark));
    if (withShutters) {
      [-1, 1].forEach(s => {
        const sh = new THREE.Mesh(new THREE.BoxGeometry(ww * 0.34, wh, 0.018), SHARED_MATS.woodWarm);
        sh.position.set(s * (ww * 0.70), 0, 0.012);
        sh.rotation.y = -s * 0.22;
        wg.add(sh);
      });
    }
    house.add(wg);
  }

  addAlpineWindow(-w * 0.30, h * 0.56, d / 2 + 0.015, 0.18, 0.20, 0, true);
  addAlpineWindow( w * 0.30, h * 0.56, d / 2 + 0.015, 0.18, 0.20, 0, true);
  addAlpineWindow(0, h + gH * 0.38, d / 2 + 0.015, 0.17, 0.18, 0, false);
  addAlpineWindow( w / 2 + 0.015, h * 0.56, 0, 0.22, 0.20, Math.PI / 2, true);
  addAlpineWindow(-w / 2 - 0.015, h * 0.56, 0, 0.22, 0.20, -Math.PI / 2, true);

  // 7. 立体木门 + 绿色圣诞花环与红色立体蝴蝶结 + 三级石板台阶
  const doorFrame = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.38, 0.045), SHARED_MATS.timberDark);
  doorFrame.position.set(0, 0.20, d / 2 + 0.012);
  house.add(doorFrame);
  const door = new THREE.Mesh(new THREE.BoxGeometry(0.19, 0.34, 0.050), SHARED_MATS.woodWarm);
  door.position.set(0, 0.19, d / 2 + 0.016);
  house.add(door);

  const wreath = new THREE.Mesh(
    new THREE.TorusGeometry(0.056, 0.020, 8, 18),
    new THREE.MeshStandardMaterial({ color: 0x155c33, roughness: 0.78 })
  );
  wreath.position.set(0, 0.26, d / 2 + 0.048);
  house.add(wreath);

  // 红色立体蝴蝶结（双耳环 + 双飘带）
  const bowGroup = new THREE.Group();
  bowGroup.position.set(0, 0.318, d / 2 + 0.058);
  [-1, 1].forEach(s => {
    const loop = new THREE.Mesh(new THREE.TorusGeometry(0.018, 0.007, 6, 12), SHARED_MATS.crimsonRibbon);
    loop.position.set(s * 0.016, 0.004, 0);
    loop.rotation.z = s * 0.4;
    bowGroup.add(loop);
    const tail = new THREE.Mesh(new THREE.BoxGeometry(0.010, 0.042, 0.006), SHARED_MATS.crimsonRibbon);
    tail.position.set(s * 0.012, -0.024, 0);
    tail.rotation.z = -s * 0.24;
    bowGroup.add(tail);
  });
  bowGroup.add(new THREE.Mesh(new THREE.SphereGeometry(0.011, 8, 8), SHARED_MATS.crimsonRibbon));
  house.add(bowGroup);

  // 三级石板台阶
  [[0.34, 0.055, 0.16, 0.028, d / 2 + 0.09], [0.40, 0.042, 0.14, 0.016, d / 2 + 0.22], [0.44, 0.032, 0.13, 0.006, d / 2 + 0.34]]
    .forEach(([sw, sh, sd, sy, sz]) => {
      const step = new THREE.Mesh(new THREE.BoxGeometry(sw, sh, sd), SHARED_MATS.stoneLight);
      step.position.set(0, sy, sz);
      step.receiveShadow = true;
      house.add(step);
    });

  // 室内溢出的温暖橙黄光源
  const warmPt = new THREE.PointLight(0xff9f34, 2.25, 4.1);
  warmPt.position.set(0, 0.36, d / 2 + 0.44);
  house.add(warmPt);
  cottageLights.push(warmPt);

  villageGroups.cottage.add(house);
})();

// 烟囱缓慢飘出的 3D 烟雾粒子
const smokeCount = 28;
const smokeData = [];
const smokeGeo = new THREE.BufferGeometry();
const smokePos = new Float32Array(smokeCount * 3);
const smokeAlpha = new Float32Array(smokeCount);
for (let i = 0; i < smokeCount; i++) {
  const age = i / smokeCount;
  smokeData.push({ age, seed: i * 1.73 });
  smokePos[i * 3] = chimneyOriginLocal.x;
  smokePos[i * 3 + 1] = chimneyOriginLocal.y + age * 0.92;
  smokePos[i * 3 + 2] = chimneyOriginLocal.z;
  smokeAlpha[i] = Math.sin(age * Math.PI) * 0.45;
}
smokeGeo.setAttribute("position", new THREE.BufferAttribute(smokePos, 3));
smokeGeo.setAttribute("aAlpha", new THREE.BufferAttribute(smokeAlpha, 1));
const smokeMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false,
  uniforms: { uMap: { value: SMOKE_TEX } },
  vertexShader: `
    attribute float aAlpha;
    varying float vAlpha;
    void main() {
      vAlpha = aAlpha;
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      gl_PointSize = clamp((1.0 - aAlpha * 0.28) * (162.0 / max(2.0, -mv.z)), 4.0, 26.0);
      gl_Position = projectionMatrix * mv;
    }
  `,
  fragmentShader: `
    uniform sampler2D uMap;
    varying float vAlpha;
    void main() {
      vec4 tex = texture2D(uMap, gl_PointCoord);
      gl_FragColor = vec4(0.84, 0.92, 0.98, tex.a * vAlpha * 0.34);
    }
  `
});
villageGroups.effects.add(new THREE.Points(smokeGeo, smokeMat));

// ---- 任务三：丰富微缩圣诞村庄（远景雪松林、前景小树、弯曲石板路、木栅栏、5 个礼物盒、雪人、完整 3D 小鹿、双复古路灯、木质长椅、树下装饰） ----
const lampItems = [];
let miniDeerGroup = null;

(function buildExpandedChristmasVillage() {
  // 1. 不同高度的远景雪松树林 + 前中景配景小圣诞树（错落景深，非排成一排）
  [
    [-1.46, -0.58, 0.66, 0.56, 202],
    [-1.02, -1.16, 0.78, 0.62, 203],
    [-0.24, -1.34, 0.70, 0.55, 204],
    [ 0.48, -1.24, 0.58, 0.48, 205],
    [ 1.24, -0.94, 0.72, 0.58, 206],
    [ 1.52, -0.32, 0.52, 0.46, 207],
    // 前中景两侧收边小型圣诞树
    [-1.46,  0.34, 0.46, 0.42, 208],
    [ 1.40,  0.54, 0.44, 0.40, 209]
  ].forEach(([tx, tz, sh, sr, sd]) => {
    buildLush3DPineTree(villageGroups.forest, tx, tz, sh, sr, false, sd);
  });

  // 2. 弯曲的积雪石板小路（从小木屋台阶蜿蜒穿过村庄前广场）
  const pathCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3( 0.54, 0, 0.36),
    new THREE.Vector3( 0.34, 0, 0.62),
    new THREE.Vector3( 0.14, 0, 0.88),
    new THREE.Vector3(-0.12, 0, 1.14),
    new THREE.Vector3(-0.46, 0, 1.30),
    new THREE.Vector3(-0.84, 0, 1.34)
  ]);
  const slabGeo = new THREE.CylinderGeometry(0.11, 0.125, 0.032, 7);
  const randP = makeRng(512);
  for (let i = 0; i < 13; i++) {
    const pt = pathCurve.getPoint(i / 12);
    const sx = pt.x + (randP() - 0.5) * 0.04;
    const sz = pt.z + (randP() - 0.5) * 0.04;
    const slab = new THREE.Mesh(slabGeo, i % 2 === 0 ? SHARED_MATS.stoneLight : SHARED_MATS.stoneDark);
    slab.position.set(sx, getInteriorSnowY(sx, sz) + 0.008, sz);
    slab.scale.set(0.85 + randP() * 0.45, 1.0, 0.65 + randP() * 0.35);
    slab.rotation.y = randP() * Math.PI;
    slab.receiveShadow = true;
    villageGroups.props.add(slab);
  }

  // 3. 精致覆雪木栅栏（左后段 + 右前段呼应）
  function buildCurvedFence(startAng, stepAng, count, rad) {
    const pts = [];
    for (let i = 0; i < count; i++) {
      const a = startAng + i * stepAng;
      const fx = Math.cos(a) * rad, fz = Math.sin(a) * rad;
      const fy = getInteriorSnowY(fx, fz);
      pts.push(new THREE.Vector3(fx, fy + 0.21, fz));
      const post = new THREE.Mesh(new THREE.BoxGeometry(0.040, 0.29, 0.040), SHARED_MATS.woodWarm);
      post.position.set(fx, fy + 0.13, fz);
      villageGroups.props.add(post);
      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.028, 8, 6), SHARED_MATS.snow);
      cap.scale.set(1, 0.55, 1); cap.position.set(fx, fy + 0.28, fz);
      villageGroups.props.add(cap);
    }
    const curve = new THREE.CatmullRomCurve3(pts);
    villageGroups.props.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 24, 0.015, 6, false), SHARED_MATS.woodWarm));
    const lowRail = new THREE.Mesh(new THREE.TubeGeometry(curve, 24, 0.014, 6, false), SHARED_MATS.woodWarm);
    lowRail.position.y = -0.10;
    villageGroups.props.add(lowRail);
  }
  buildCurvedFence(2.05, 0.23, 7, 1.56);
  buildCurvedFence(0.32, 0.21, 5, 1.58);

  // 4. 五个不同尺寸的圣诞礼物盒 + 树下散落圣诞装饰品
  function addGiftBox(gx, gz, w, h, d, boxCol, ribCol, rotY) {
    const g = new THREE.Group();
    g.position.set(gx, getInteriorSnowY(gx, gz) + h / 2 - 0.01, gz);
    g.rotation.y = rotY;
    const bMat = new THREE.MeshStandardMaterial({ color: boxCol, roughness: 0.36, metalness: 0.14 });
    const rMat = new THREE.MeshStandardMaterial({ color: ribCol, roughness: 0.22, metalness: 0.68 });
    g.add(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), bMat));
    g.add(new THREE.Mesh(new THREE.BoxGeometry(w + 0.01, h + 0.01, d * 0.20), rMat));
    g.add(new THREE.Mesh(new THREE.BoxGeometry(w * 0.20, h + 0.01, d + 0.01), rMat));
    const b1 = new THREE.Mesh(new THREE.TorusGeometry(w * 0.18, 0.011, 6, 12), rMat);
    b1.position.y = h / 2 + 0.018; g.add(b1);
    const b2 = b1.clone(); b2.rotation.y = Math.PI / 2; g.add(b2);
    villageGroups.props.add(g);
  }
  if (CFG.show_tree_gifts) {
    addGiftBox(-0.80,  0.54, 0.25, 0.17, 0.21, 0xb81a2a, 0xf2cb74,  0.34);
    addGiftBox(-0.52,  0.66, 0.17, 0.21, 0.17, 0xe8c474, 0xb81a2a, -0.45);
    addGiftBox(-1.02,  0.34, 0.19, 0.15, 0.19, 0x246785, 0xf4f9ff,  0.72);
    addGiftBox(-0.30,  0.52, 0.15, 0.13, 0.15, 0x1a5e3c, 0xf2cb74,  0.18);
    addGiftBox(-0.64,  0.78, 0.13, 0.11, 0.16, 0x7c2348, 0xf5dca0, -0.22);
  }

  // 树下圣诞装饰品（散落的金色/红色金属球 + 迷你拐杖糖）
  const floorOrbGeo = new THREE.SphereGeometry(0.044, 12, 10);
  [[-0.42, 0.42, 0xc81c2e], [-0.88, 0.68, 0xf0c975], [-0.22, 0.34, 0xe6eef6]].forEach(([ox, oz, col]) => {
    const m = new THREE.Mesh(floorOrbGeo, new THREE.MeshStandardMaterial({ color: col, metalness: 0.88, roughness: 0.16, envMap: envTex }));
    m.position.set(ox, getInteriorSnowY(ox, oz) + 0.035, oz);
    villageGroups.props.add(m);
  });
  const caneCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 0.16, 0),
    new THREE.Vector3(0.03, 0.21, 0), new THREE.Vector3(0.065, 0.18, 0)
  ]);
  const cane = new THREE.Mesh(new THREE.TubeGeometry(caneCurve, 16, 0.011, 6, false), SHARED_MATS.crimsonRibbon);
  cane.position.set(-0.68, getInteriorSnowY(-0.68, 0.62) + 0.01, 0.62);
  cane.rotation.set(0.32, 0.6, -0.28);
  villageGroups.props.add(cane);

  // 5. 精致 3D 雪人
  const sm = new THREE.Group();
  const smx = -0.20, smz = 0.86;
  sm.position.set(smx, getInteriorSnowY(smx, smz) - 0.02, smz);
  sm.rotation.y = 0.28;
  const bBot = new THREE.Mesh(new THREE.SphereGeometry(0.142, 16, 12), SHARED_MATS.snow); bBot.position.y = 0.12; sm.add(bBot);
  const bMid = new THREE.Mesh(new THREE.SphereGeometry(0.104, 16, 12), SHARED_MATS.snow); bMid.position.y = 0.28; sm.add(bMid);
  const bTop = new THREE.Mesh(new THREE.SphereGeometry(0.074, 16, 12), SHARED_MATS.snow); bTop.position.y = 0.415; sm.add(bTop);

  const scarf = new THREE.Mesh(new THREE.TorusGeometry(0.075, 0.021, 8, 16), SHARED_MATS.crimsonRibbon);
  scarf.rotation.x = Math.PI / 2; scarf.position.y = 0.35; sm.add(scarf);
  const scarfTail = new THREE.Mesh(new THREE.BoxGeometry(0.030, 0.11, 0.015), SHARED_MATS.crimsonRibbon);
  scarfTail.position.set(0.055, 0.295, 0.072); scarfTail.rotation.z = 0.24; sm.add(scarfTail);

  const carrot = new THREE.Mesh(new THREE.ConeGeometry(0.015, 0.076, 8), new THREE.MeshStandardMaterial({ color: 0xf2761c, roughness: 0.56 }));
  carrot.rotation.x = Math.PI / 2; carrot.position.set(0, 0.412, 0.090); sm.add(carrot);

  const coalMat = new THREE.MeshStandardMaterial({ color: 0x161618, roughness: 0.38 });
  [-0.026, 0.026].forEach(ex => {
    const eye = new THREE.Mesh(new THREE.SphereGeometry(0.011, 8, 8), coalMat);
    eye.position.set(ex, 0.436, 0.066); sm.add(eye);
  });
  [0.24, 0.29, 0.33].forEach(by => {
    const btn = new THREE.Mesh(new THREE.SphereGeometry(0.009, 6, 6), coalMat);
    btn.position.set(0, by, 0.098); sm.add(btn);
  });
  const hatBrim = new THREE.Mesh(new THREE.CylinderGeometry(0.088, 0.088, 0.014, 16), coalMat); hatBrim.position.y = 0.48; sm.add(hatBrim);
  const hatBand = new THREE.Mesh(new THREE.CylinderGeometry(0.061, 0.061, 0.018, 16), SHARED_MATS.champagneGold); hatBand.position.y = 0.496; sm.add(hatBand);
  const hatTop  = new THREE.Mesh(new THREE.CylinderGeometry(0.056, 0.060, 0.082, 16), coalMat); hatTop.position.y = 0.532; sm.add(hatTop);
  [-1, 1].forEach(s => {
    const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.009, 0.16, 6), SHARED_MATS.trunkWood);
    arm.position.set(s * 0.14, 0.30, 0.01); arm.rotation.z = -s * 1.04; sm.add(arm);
  });
  villageGroups.props.add(sm);

  // 6. 具有完整身体结构的 3D 圣诞小鹿（躯干、胸腹、颈部、头部、耳朵、四肢蹄部、白尾、分支鹿角）
  
(function buildMiniatureVillageDeer() {
  const deer = new THREE.Group();

  const dx = 0.64, dz = 0.92;
  deer.position.set(
    dx,
    getInteriorSnowY(dx, dz) - 0.01,
    dz
  );
  deer.rotation.y = -2.18;
  deer.scale.setScalar(1.12);

  // 写实驯鹿材质
  const coatMat = new THREE.MeshStandardMaterial({
    color: 0x79513a,
    roughness: 0.94
  });

  const coatLight = new THREE.MeshStandardMaterial({
    color: 0xa77a55,
    roughness: 0.96
  });

  const bellyMat = new THREE.MeshStandardMaterial({
    color: 0xd9c9b4,
    roughness: 0.98
  });

  const darkMat = new THREE.MeshStandardMaterial({
    color: 0x30231d,
    roughness: 0.72
  });

  const hoofMat = new THREE.MeshStandardMaterial({
    color: 0x29221e,
    roughness: 0.8
  });

  const antlerMat = new THREE.MeshStandardMaterial({
    color: 0xc8ae88,
    roughness: 0.78
  });

  const pinkMat = new THREE.MeshStandardMaterial({
    color: 0x9d6c60,
    roughness: 0.9
  });

  function ellipsoid(parent, material, pos, scale, detail=20) {
    const m = new THREE.Mesh(
      new THREE.SphereGeometry(1, detail, detail),
      material
    );
    m.position.set(...pos);
    m.scale.set(...scale);
    parent.add(m);
    return m;
  }

  function bone(parent, start, end, radiusA, radiusB, material) {
    const a = new THREE.Vector3(...start);
    const b = new THREE.Vector3(...end);
    const dir = new THREE.Vector3().subVectors(b, a);
    const mesh = new THREE.Mesh(
      new THREE.CylinderGeometry(
        radiusB, radiusA, dir.length(), 10
      ),
      material
    );
    mesh.position.copy(a).add(b).multiplyScalar(0.5);
    mesh.quaternion.setFromUnitVectors(
      new THREE.Vector3(0, 1, 0),
      dir.normalize()
    );
    parent.add(mesh);
    return mesh;
  }

  // 1. 躯干：肩部、胸腔、腹部和臀部形成自然轮廓
  ellipsoid(deer, coatMat, [-0.015, 0.285, 0], [0.245, 0.115, 0.105]);
  ellipsoid(deer, coatLight, [0.105, 0.305, 0], [0.12, 0.105, 0.108]);
  ellipsoid(deer, bellyMat, [0.005, 0.235, 0], [0.18, 0.065, 0.083]);
  ellipsoid(deer, coatMat, [-0.18, 0.29, 0], [0.095, 0.105, 0.10]);

  // 2. 颈部：向前上方自然倾斜
  ellipsoid(deer, coatMat, [0.155, 0.395, 0], [0.085, 0.17, 0.078])
    .rotation.z = -0.38;

  ellipsoid(deer, coatLight, [0.198, 0.438, 0], [0.055, 0.12, 0.065])
    .rotation.z = -0.38;

  // 3. 头部独立分组，保留轻微转头动画
  const headUnit = new THREE.Group();
  headUnit.position.set(0.205, 0.49, 0);
  deer.add(headUnit);

  // 头骨、脸颊、额头
  ellipsoid(headUnit, coatMat, [0.015, 0.035, 0],
    [0.105, 0.075, 0.067]);

  ellipsoid(headUnit, coatLight, [0.075, 0.025, 0],
    [0.09, 0.052, 0.052]);

  // 向前延伸的口鼻部
  ellipsoid(headUnit, bellyMat, [0.145, -0.005, 0],
    [0.085, 0.035, 0.038]);

  ellipsoid(headUnit, darkMat, [0.213, 0.004, 0],
    [0.025, 0.021, 0.029]);

  // 鼻孔
  [-1, 1].forEach(s => {
    ellipsoid(headUnit, darkMat,
      [0.224, 0.011, s * 0.014],
      [0.006, 0.006, 0.005], 8
    );
  });

  // 4. 眼睛：两侧深棕眼球和微小高光
  [-1, 1].forEach(s => {
    ellipsoid(headUnit, darkMat,
      [0.045, 0.064, s * 0.059],
      [0.014, 0.014, 0.009], 12
    );

    ellipsoid(headUnit, new THREE.MeshBasicMaterial({
      color: 0xffffff
    }), [0.049, 0.069, s * 0.067],
      [0.004, 0.004, 0.003], 8
    );

    // 细长耳朵
    const ear = ellipsoid(
      headUnit,
      coatLight,
      [-0.015, 0.115, s * 0.078],
      [0.024, 0.065, 0.017],
      16
    );
    ear.rotation.z = -0.45;

    ellipsoid(
      headUnit,
      pinkMat,
      [-0.006, 0.117, s * 0.091],
      [0.012, 0.043, 0.006],
      12
    );
  });

  // 5. 鹿角：使用弯曲管线形成自然主干和分叉
  function addAntler(side) {
    const antler = new THREE.Group();
    antler.position.set(-0.005, 0.105, side * 0.035);
    headUnit.add(antler);

    function branch(points, radius) {
      const curve = new THREE.CatmullRomCurve3(
        points.map(p => new THREE.Vector3(...p))
      );
      const mesh = new THREE.Mesh(
        new THREE.TubeGeometry(curve, 18, radius, 7, false),
        antlerMat
      );
      antler.add(mesh);
    }

    branch([
      [0, 0, 0],
      [-0.01, 0.065, 0],
      [-0.025, 0.125, side * 0.008],
      [-0.035, 0.19, side * 0.014],
      [-0.025, 0.235, side * 0.018]
    ], 0.008);

    branch([
      [-0.015, 0.08, 0],
      [0.025, 0.13, side * 0.018],
      [0.045, 0.18, side * 0.025]
    ], 0.0055);

    branch([
      [-0.027, 0.15, side * 0.008],
      [-0.075, 0.19, side * 0.016],
      [-0.09, 0.24, side * 0.02]
    ], 0.005);

    branch([
      [-0.033, 0.19, side * 0.014],
      [-0.005, 0.22, side * 0.018],
      [0.01, 0.27, side * 0.022]
    ], 0.0045);
  }

  addAntler(-1);
  addAntler(1);

  // 6. 四肢：分成大腿、小腿和蹄部
  const legs = [];

  [
    {x:0.13, z:0.065, front:true},
    {x:0.13, z:-0.065, front:true},
    {x:-0.16, z:0.065, front:false},
    {x:-0.16, z:-0.065, front:false}
  ].forEach((p, index) => {
    const leg = new THREE.Group();
    leg.position.set(p.x, 0.25, p.z);
    deer.add(leg);

    const upperLength = p.front ? 0.105 : 0.095;
    const lowerLength = 0.105;

    // 大腿
    bone(leg,
      [0, 0, 0],
      [p.front ? 0.005 : -0.012, -upperLength, 0],
      0.025, 0.017, coatMat
    );

    // 膝部
    ellipsoid(leg, coatLight,
      [p.front ? 0.005 : -0.012, -upperLength, 0],
      [0.018, 0.021, 0.018], 12
    );

    // 小腿
    bone(leg,
      [p.front ? 0.005 : -0.012, -upperLength, 0],
      [0.008, -upperLength-lowerLength, 0],
      0.014, 0.009, coatMat
    );

    // 蹄部
    const hoof = new THREE.Mesh(
      new THREE.CylinderGeometry(0.012, 0.016, 0.026, 10),
      hoofMat
    );
    hoof.position.set(0.008, -upperLength-lowerLength-0.008, 0);
    leg.add(hoof);

    legs.push(leg);
  });

  // 7. 短尾巴与白色尾尖
  ellipsoid(deer, coatMat, [-0.265, 0.32, 0],
    [0.035, 0.026, 0.026], 12);

  ellipsoid(deer, bellyMat, [-0.29, 0.32, 0],
    [0.016, 0.021, 0.021], 12);

  // 8. 红色皮革项圈和金色铃铛
  const collar = new THREE.Mesh(
    new THREE.TorusGeometry(0.055, 0.009, 8, 24),
    new THREE.MeshStandardMaterial({
      color: 0x8f2934,
      roughness: 0.55
    })
  );
  collar.position.set(0.17, 0.385, 0);
  collar.rotation.z = -0.4;
  deer.add(collar);

  const bell = new THREE.Mesh(
    new THREE.SphereGeometry(0.016, 12, 10),
    SHARED_MATS.champagneGold
  );
  bell.position.set(0.20, 0.365, 0);
  deer.add(bell);

  deer.userData.headUnit = headUnit;
  deer.userData.legs = legs;

  miniDeerGroup = deer;
  villageGroups.props.add(deer);
})();

  // 7. 两盏暖黄色复古路灯（木屋路旁 + 左侧石板路拐角）
  function addVintageStreetLamp(lx, lz, scale = 1.0) {
    const lamp = new THREE.Group();
    lamp.position.set(lx, getInteriorSnowY(lx, lz) - 0.02, lz);
    lamp.scale.setScalar(scale);

    const ped = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.058, 0.14, 10), SHARED_MATS.wroughtIron);
    ped.position.y = 0.07; lamp.add(ped);
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.023, 0.72, 10), SHARED_MATS.wroughtIron);
    pole.position.y = 0.48; lamp.add(pole);
    const cross = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.18, 6), SHARED_MATS.wroughtIron);
    cross.rotation.z = Math.PI / 2; cross.position.y = 0.76; lamp.add(cross);

    const bulbMat = new THREE.MeshStandardMaterial({
      color: 0xfff5d0, emissive: 0xffb648, emissiveIntensity: 2.35, roughness: 0.16
    });
    const lantern = new THREE.Mesh(new THREE.CylinderGeometry(0.052, 0.035, 0.12, 6), bulbMat);
    lantern.position.y = 0.89; lamp.add(lantern);
    const cap = new THREE.Mesh(new THREE.ConeGeometry(0.074, 0.068, 6), SHARED_MATS.wroughtIron);
    cap.position.y = 0.985; lamp.add(cap);
    const snowCap = new THREE.Mesh(new THREE.ConeGeometry(0.062, 0.036, 6), SHARED_MATS.snow);
    snowCap.position.y = 1.015; lamp.add(snowCap);

    const halo = new THREE.Sprite(new THREE.SpriteMaterial({
      map: WARM_GLOW_TEX, color: 0xffcf76, transparent: true, opacity: 0.70,
      blending: THREE.AdditiveBlending, depthWrite: false
    }));
    halo.scale.set(0.52, 0.52, 1); halo.position.y = 0.89; lamp.add(halo);

    const ptLight = new THREE.PointLight(0xffbb58, 1.35, 2.7);
    ptLight.position.y = 0.88; lamp.add(ptLight);

    villageGroups.props.add(lamp);
    lampItems.push({ bulbMat, halo, light: ptLight, phase: lx * 2.1 + lz });
  }
  addVintageStreetLamp( 0.24, 0.54, 1.00);
  addVintageStreetLamp(-1.12, 0.62, 0.92);

  // 8. 小型覆雪木质长椅（位于左侧路灯旁，面向弯曲小路）
  const bench = new THREE.Group();
  const bx = -0.84, bz = 0.96;
  bench.position.set(bx, getInteriorSnowY(bx, bz) - 0.01, bz);
  bench.rotation.y = 0.74;
  [-0.14, 0.14].forEach(sx => {
    const legF = new THREE.Mesh(new THREE.BoxGeometry(0.018, 0.11, 0.018), SHARED_MATS.wroughtIron);
    legF.position.set(sx, 0.055, 0.055); bench.add(legF);
    const legB = new THREE.Mesh(new THREE.BoxGeometry(0.018, 0.22, 0.018), SHARED_MATS.wroughtIron);
    legB.position.set(sx, 0.11, -0.055); bench.add(legB);
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.016, 0.13), SHARED_MATS.wroughtIron);
    arm.position.set(sx, 0.14, 0); bench.add(arm);
  });
  [-0.032, 0.0, 0.032].forEach(sz => {
    const slat = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.016, 0.024), SHARED_MATS.woodWarm);
    slat.position.set(0, 0.105, sz); bench.add(slat);
  });
  [0.16, 0.205].forEach(by => {
    const backSlat = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.026, 0.016), SHARED_MATS.woodWarm);
    backSlat.position.set(0, by, -0.052); backSlat.rotation.x = -0.14; bench.add(backSlat);
  });
  const benchSnow = new THREE.Mesh(new THREE.BoxGeometry(0.30, 0.018, 0.032), SHARED_MATS.snow);
  benchSnow.position.set(-0.02, 0.225, -0.050); bench.add(benchSnow);
  villageGroups.props.add(bench);
})();

// ---- 球内雪花系统（严格限定于球壳内轻柔飘落） ----
const innerSnowCount = isMobileDevice ? 116 : 165;
const innerSnowPos = new Float32Array(innerSnowCount * 3);
const innerSnowSize = new Float32Array(innerSnowCount);
const innerSnowFade = new Float32Array(innerSnowCount);
const innerSnowData = [];

const innerSnowMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  uniforms: { uMap: { value: SNOW_TEX }, uOpacity: { value: 0.64 } },
  vertexShader: `
    attribute float aSize;
    attribute float aFade;
    varying float vFade;
    void main() {
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      gl_PointSize = clamp(aSize * (155.0 / max(2.0, -mv.z)), 1.5, 11.0);
      vFade = aFade;
      gl_Position = projectionMatrix * mv;
    }
  `,
  fragmentShader: `
    uniform sampler2D uMap;
    uniform float uOpacity;
    varying float vFade;
    void main() {
      vec4 tex = texture2D(uMap, gl_PointCoord);
      if (tex.a < 0.03) discard;
      gl_FragColor = vec4(0.95, 0.98, 1.0, tex.a * uOpacity * vFade);
    }
  `
});

const innerSnowGeo = new THREE.BufferGeometry();
(function initInnerSnow() {
  const rand = makeRng(2026);
  for (let i = 0; i < innerSnowCount; i++) {
    const a = rand() * Math.PI * 2;
    const y = -1.0 + rand() * 3.0;
    const maxR = Math.sqrt(Math.max(0.05, Math.pow(GLOBE_R * 0.89, 2) - y * y));
    const rad = Math.pow(rand(), 0.55) * maxR;
    innerSnowData.push({
      a, radFrac: rad / Math.max(0.08, maxR), y,
      vy: 0.10 + rand() * 0.19,
      swirl: (0.07 + rand() * 0.20) * (rand() < 0.82 ? 1 : -1),
      ph: rand() * 6.28
    });
    innerSnowPos[i * 3] = Math.cos(a) * rad;
    innerSnowPos[i * 3 + 1] = y;
    innerSnowPos[i * 3 + 2] = Math.sin(a) * rad;
    innerSnowSize[i] = 0.18 + Math.pow(rand(), 1.5) * 0.30;
  }
  innerSnowGeo.setAttribute("position", new THREE.BufferAttribute(innerSnowPos, 3));
  innerSnowGeo.setAttribute("aSize", new THREE.BufferAttribute(innerSnowSize, 1));
  innerSnowGeo.setAttribute("aFade", new THREE.BufferAttribute(innerSnowFade, 1));
})();
const innerSnowPoints = new THREE.Points(innerSnowGeo, innerSnowMat);
villageGroups.effects.add(innerSnowPoints);

const clickPulseLight = new THREE.PointLight(0x88efff, 0.0, 6.5);
clickPulseLight.position.set(0, 0.25, 0);
globeInterior.add(clickPulseLight);

// ---- 任务五：水晶玻璃升级（厚度感、强化 Fresnel、两侧冰蓝轮廓光、球面折射畸变边、左上柔和白高光、右上窗户反射、细腻微冰晶，保持中心清透） ----
const glassShellGroup = new THREE.Group();
globeRoot.add(glassShellGroup);

// 1. 内层玻璃壁（BackSide 真实光学厚度感，去霓虹化）
const innerWallMat = new THREE.ShaderMaterial({
  side: THREE.BackSide, transparent: true, depthWrite: false,
  uniforms: { uPulse: { value: 0 }, uTime: { value: 0 } },
  vertexShader: `
    varying vec3 vNormalV; varying vec3 vViewPos; varying vec3 vLocalPos;
    void main() {
      vLocalPos = position;
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      vViewPos = -mv.xyz; vNormalV = normalize(normalMatrix * normal);
      gl_Position = projectionMatrix * mv;
    }
  `,
  fragmentShader: `
    uniform float uPulse; uniform float uTime;
    varying vec3 vNormalV; varying vec3 vViewPos; varying vec3 vLocalPos;
    void main() {
      vec3 N = normalize(-vNormalV), V = normalize(vViewPos);
      float ndv = max(dot(N, V), 0.0);
      float thick = pow(1.0 - ndv, 4.4);
      vec3 col = mix(vec3(0.78, 0.84, 0.89), vec3(0.96, 0.98, 0.99), thick);
      gl_FragColor = vec4(col, clamp(thick * (0.20 + uPulse * 0.10), 0.0, 0.42));
    }
  `
});
const innerWall = new THREE.Mesh(new THREE.SphereGeometry(GLOBE_R * 0.978, 72, 48), innerWallMat);
innerWall.renderOrder = 1;
glassShellGroup.add(innerWall);

// 2. 外层极清透光学玻璃（低反射克制，避免荧光发光感）
const outerPhysGlass = new THREE.Mesh(
  new THREE.SphereGeometry(GLOBE_R, 64, 64),
  new THREE.MeshPhysicalMaterial({
    color: 0xffffff,
    transparent: true,
    opacity: 0.24,
    transmission: 0.96,
    thickness: 0.16,
    ior: 1.45,
    attenuationColor: new THREE.Color(0xbadfff),
    attenuationDistance: 4.0,
    roughness: 0.05,
    metalness: 0.0,
    clearcoat: 0.92,
    clearcoatRoughness: 0.03,
    reflectivity: 0.72,
    envMap: envTex,
    envMapIntensity: 0.95,
    depthWrite: false
  })
);
outerPhysGlass.renderOrder = 2;
innerSnowPoints.renderOrder = 3;
glassShellGroup.add(outerPhysGlass);

// 3. 外层自然光学水晶着色器（去除霓虹蓝边与发亮蓄能，保留真实透明折射与窗光反射）
const outerGlassShaderMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false,
  uniforms: { uPulse: { value: 0.0 }, uGlowBoost: { value: 0.0 }, uTime: { value: 0.0 } },
  vertexShader: `
    varying vec3 vNormalV; varying vec3 vViewPos; varying vec3 vLocalPos;
    void main() {
      vLocalPos = position;
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      vViewPos = -mv.xyz; vNormalV = normalize(normalMatrix * normal);
      gl_Position = projectionMatrix * mv;
    }
  `,
  fragmentShader: `
    uniform float uPulse; uniform float uGlowBoost; uniform float uTime;
    varying vec3 vNormalV; varying vec3 vViewPos; varying vec3 vLocalPos;

    float hash31(vec3 p) {
      p = fract(p * 0.1031);
      p += dot(p, p.yzx + 33.33);
      return fract((p.x + p.y) * p.z);
    }

    void main() {
      vec3 N = normalize(vNormalV), V = normalize(vViewPos);
      float ndv = max(dot(N, V), 0.0);

      // 真实光学玻璃 Fresnel 边缘反射（淡银白玻璃质感，彻底消除霓虹青蓝边缘）
      float fresnel = pow(1.0 - ndv, 3.8);
      float rimSharp = pow(1.0 - ndv, 8.5);
      float sideMask = smoothstep(0.32, 0.94, abs(N.x));
      float botMask = smoothstep(-2.30, -1.25, vLocalPos.y);

      vec3 glassRimCol = mix(
        vec3(0.62, 0.79, 0.95),
        vec3(0.89, 0.95, 1.00),
        rimSharp
      );
      vec3 col = glassRimCol;
      float alpha = (fresnel * (0.14 + 0.09 * sideMask) + rimSharp * 0.42) * (0.28 + 0.72 * botMask);

      vec3 R = reflect(-V, N);

      // 左上角柔和自然白色高光
      vec3 keyDir = normalize(vec3(-0.56, 0.62, 0.55));
      float keySpec = pow(max(dot(N, normalize(keyDir + V)), 0.0), 46.0);
      float keySoft = pow(max(dot(N, normalize(keyDir + V)), 0.0), 12.0) * 0.12;
      col += vec3(1.0, 1.0, 1.0) * (keySpec * 0.62 + keySoft);
      alpha += keySpec * 0.13 + keySoft * 0.10;

      // 右上方柔和的四格窗倒影
      vec2 wp = R.xy - vec2(0.44, 0.44);
      float ca = 0.90, sa = 0.43;
      vec2 wr = vec2(wp.x * ca - wp.y * sa, wp.x * sa + wp.y * ca);
      float winBox = (1.0 - smoothstep(0.16, 0.21, abs(wr.x))) * (1.0 - smoothstep(0.10, 0.14, abs(wr.y)))
                   * smoothstep(0.010, 0.022, abs(wr.x)) * smoothstep(0.010, 0.022, abs(wr.y))
                   * step(0.0, R.z);
      col = mix(col, vec3(0.95, 0.97, 0.99), winBox * 0.52);
      alpha += winBox * 0.105;

      // 极少量自然微霜晶（克制不发亮）
      vec3 cell = floor(vLocalPos * 26.0);
      float frostSeed = hash31(cell);
      float frostMask = smoothstep(0.990, 0.999, frostSeed) * ((1.0 - smoothstep(-1.6, -0.5, vLocalPos.y)) * 0.45 + fresnel * 0.45);
      float frostTwinkle = 0.60 + 0.40 * sin(uTime * 1.5 + frostSeed * 40.0);
      col += vec3(0.92, 0.95, 0.98) * frostMask * frostTwinkle * 0.45;
      alpha += frostMask * frostTwinkle * 0.16;

      // 点击水晶球时的轻微柔白微光（移除破球前霓虹蓄能）
      col += vec3(0.92, 0.96, 1.0) * (uPulse * 0.22);
      alpha += uPulse * 0.08;

      gl_FragColor = vec4(col, clamp(alpha, 0.0, 0.72));
    }
  `
});
const outerShaderSphere = new THREE.Mesh(new THREE.SphereGeometry(GLOBE_R * 1.005, 64, 64), outerGlassShaderMat);
outerShaderSphere.renderOrder = 4;
glassShellGroup.add(outerShaderSphere);


// ---- 任务六：巴洛克深红胡桃木底座升级（程序化胡桃木纹 + 多层金属包边 + 独立浮雕卷草 + 精致中央徽章 + 细小铆钉 + 接触金属托环） ----
const baseGroup = new THREE.Group();
globeRoot.add(baseGroup);

function createBronzePatina() {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 128;
  const paint = canvas.getContext("2d");
  paint.fillStyle = "#797979";
  paint.fillRect(0, 0, canvas.width, canvas.height);
  const random = makeRng(146);
  for (let i = 0; i < 9600; i++) {
    const gray = Math.round(77 + random() * 95);
    paint.fillStyle = "rgb(" + gray + "," + gray + "," + gray + ")";
    paint.fillRect(random() * 512, random() * 128, 1 + random() * 8, 1);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.wrapS = THREE.RepeatWrapping;
  texture.repeat.x = 4;
  return texture;
}

(function buildBronzeBase() {
  const patina = createBronzePatina();
  const bronzeBodyMat = new THREE.MeshStandardMaterial({
    color: 0x6b4b37,
    roughnessMap: patina,
    bumpMap: patina,
    bumpScale: 0.0035,
    roughness: 0.76,
    metalness: 0.81,
    envMapIntensity: 1.55
  });
  const champagneGoldMat = SHARED_MATS.champagneGold;
  const darkBronzeMat = new THREE.MeshStandardMaterial({
    color: 0x3b2a19, metalness: 0.85, roughness: 0.34, envMap: envTex, envMapIntensity: 1.4
  });
  const enamelCrimsonMat = new THREE.MeshStandardMaterial({
    color: 0x6e1018, roughness: 0.22, metalness: 0.32, envMap: envTex, envMapIntensity: 1.5
  });

  // 1. 底座与球体接触位置的精密金属托环 + 40 颗托爪铆钉
  const collarProfile = [
    new THREE.Vector2(1.76, -1.45), new THREE.Vector2(1.96, -1.45),
    new THREE.Vector2(2.06, -1.51), new THREE.Vector2(2.10, -1.60),
    new THREE.Vector2(1.97, -1.67), new THREE.Vector2(1.88, -1.67)
  ];
  baseGroup.add(new THREE.Mesh(new THREE.LatheGeometry(collarProfile, 72), champagneGoldMat));

  const dummy = new THREE.Object3D();
  const prongInst = new THREE.InstancedMesh(new THREE.SphereGeometry(0.034, 8, 6), champagneGoldMat, 40);
  for (let i = 0; i < 40; i++) {
    const a = (i / 40) * Math.PI * 2;
    dummy.position.set(Math.cos(a) * 1.98, -1.46, Math.sin(a) * 1.98);
    dummy.scale.set(0.95, 1.38, 0.95);
    dummy.updateMatrix();
    prongInst.setMatrixAt(i, dummy.matrix);
  }
  prongInst.instanceMatrix.needsUpdate = true;
  baseGroup.add(prongInst);

  // 2. 深古铜车削主体
  const baseProfile = [
    new THREE.Vector2(0.00, -2.86),
    new THREE.Vector2(2.34, -2.86),
    new THREE.Vector2(2.42, -2.75),
    new THREE.Vector2(2.26, -2.62),
    new THREE.Vector2(2.15, -2.47),
    new THREE.Vector2(2.00, -2.02),
    new THREE.Vector2(2.08, -1.80),
    new THREE.Vector2(2.24, -1.70),
    new THREE.Vector2(2.24, -1.62),
    new THREE.Vector2(0.00, -1.62)
  ];
  const baseBody = new THREE.Mesh(new THREE.LatheGeometry(baseProfile, 96), bronzeBodyMat);
  baseBody.castShadow = true; baseBody.receiveShadow = true;
  baseGroup.add(baseBody);

  // 3. 多层环形香槟金包边
  [
    [-1.66, 2.24, 0.044],
    [-1.79, 2.08, 0.030],
    [-1.94, 2.01, 0.022],
    [-2.42, 2.13, 0.024],
    [-2.55, 2.21, 0.042],
    [-2.73, 2.38, 0.050]
  ].forEach(([ry, rad, tube], idx) => {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(rad, tube, 12, 72), idx % 2 === 0 ? champagneGoldMat : darkBronzeMat);
    ring.rotation.x = Math.PI / 2; ring.position.y = ry;
    baseGroup.add(ring);
  });

  // 4. 上下双圈细小金属铆钉（168 颗 InstancedMesh）
  const rivetInst = new THREE.InstancedMesh(new THREE.SphereGeometry(0.032, 8, 6), champagneGoldMat, 168);
  let rIdx = 0;
  [[-1.86, 2.03, 80], [-2.49, 2.18, 88]].forEach(([by, br, n]) => {
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      dummy.position.set(Math.cos(a) * br, by, Math.sin(a) * br);
      dummy.scale.set(1.0, 1.0, 1.0);
      dummy.updateMatrix();
      rivetInst.setMatrixAt(rIdx++, dummy.matrix);
    }
  });
  rivetInst.instanceMatrix.needsUpdate = true;
  baseGroup.add(rivetInst);

  // 5. 精致中央徽章（正面与背面双主徽章）+ 侧方浮雕徽章 + 独立巴洛克卷草纹
  const medCount = 8;
  const petalGeo = new THREE.SphereGeometry(0.074, 10, 8); petalGeo.scale(0.50, 1.68, 0.38);

  for (let i = 0; i < medCount; i++) {
    const ang = (i / medCount) * Math.PI * 2;
    const isHeroCrest = (i === 0 || i === 4);
    const med = new THREE.Group();
    const rSurf = 2.06;
    med.position.set(Math.sin(ang) * rSurf, -2.18, Math.cos(ang) * rSurf);
    med.rotation.y = ang; med.rotation.x = -0.14;

    if (isHeroCrest) {
      // 精致中央皇家徽章（椭圆形浮雕框 + 深红珐琅底 + 香槟金星徽 + 顶部皇冠结）
      const frame = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.042, 10, 24), champagneGoldMat);
      frame.scale.set(1.22, 0.96, 0.72); frame.position.z = 0.035; med.add(frame);
      const innerPlate = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.27, 0.038, 20), enamelCrimsonMat);
      innerPlate.rotation.x = Math.PI / 2; innerPlate.scale.set(1.20, 1.0, 0.94); innerPlate.position.z = 0.020; med.add(innerPlate);
      const centerJewel = new THREE.Mesh(new THREE.OctahedronGeometry(0.095, 0), champagneGoldMat);
      centerJewel.scale.set(1.0, 1.15, 0.45); centerJewel.position.z = 0.056; med.add(centerJewel);
      const crownDot = new THREE.Mesh(new THREE.SphereGeometry(0.055, 10, 8), champagneGoldMat);
      crownDot.position.set(0, 0.29, 0.048); med.add(crownDot);
    } else {
      const dish = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.26, 0.040, 18), darkBronzeMat);
      dish.rotation.x = Math.PI / 2; med.add(dish);
      const dome = new THREE.Mesh(new THREE.SphereGeometry(0.10, 12, 10), champagneGoldMat);
      dome.scale.set(1, 1, 0.56); dome.position.z = 0.036; med.add(dome);
      for (let p = 0; p < 10; p++) {
        const pa = (p / 10) * Math.PI * 2;
        const petal = new THREE.Mesh(petalGeo, champagneGoldMat);
        petal.position.set(Math.cos(pa) * 0.17, Math.sin(pa) * 0.17, 0.030);
        petal.rotation.z = pa - Math.PI / 2;
        med.add(petal);
      }
    }
    baseGroup.add(med);

    // 独立 3D 对称巴洛克卷草纹
    const mAng = ((i + 0.5) / medCount) * Math.PI * 2;
    const scrollG = new THREE.Group();
    scrollG.position.set(Math.sin(mAng) * rSurf, -2.18, Math.cos(mAng) * rSurf);
    scrollG.rotation.y = mAng; scrollG.rotation.x = -0.14;
    [-1, 1].forEach(side => {
      const sc = new THREE.CatmullRomCurve3([
        new THREE.Vector3(side * 0.03,  0.18, 0.030),
        new THREE.Vector3(side * 0.24,  0.22, 0.054),
        new THREE.Vector3(side * 0.36,  0.03, 0.048),
        new THREE.Vector3(side * 0.19, -0.19, 0.054),
        new THREE.Vector3(side * 0.06, -0.09, 0.038)
      ]);
      scrollG.add(new THREE.Mesh(new THREE.TubeGeometry(sc, 20, 0.032, 8, false), champagneGoldMat));
    });
    const knot = new THREE.Mesh(new THREE.SphereGeometry(0.058, 10, 8), champagneGoldMat);
    knot.position.set(0, 0, 0.052); scrollG.add(knot);
    baseGroup.add(scrollG);
  }

  // 6. 4 只厚重香槟金雕花支脚
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2 + Math.PI / 4;
    const foot = new THREE.Mesh(new THREE.SphereGeometry(0.18, 14, 12), champagneGoldMat);
    foot.scale.set(1.15, 0.66, 1.15);
    foot.position.set(Math.cos(a) * 2.06, -2.88, Math.sin(a) * 2.06);
    baseGroup.add(foot);
  }
})();

function smooth01(value) {
  const t = THREE.MathUtils.clamp(value, 0, 1);
  return t * t * (3 - 2 * t);
}

const shards3D = [];
function spawn3DGlassShards() {
  const count = reducedMotion ? 20 : 48;
  for (let i = 0; i < count; i++) {
    const u = Math.random() * 2 - 1, th = Math.random() * Math.PI * 2;
    const sr = Math.sqrt(Math.max(0, 1 - u * u));
    const dir = new THREE.Vector3(Math.cos(th) * sr, u, Math.sin(th) * sr);
    const sz = 0.035 + Math.random() * 0.11;
    const geo = new THREE.TetrahedronGeometry(sz, 0); geo.scale(1.4, 0.18, 1.1);
    const mat = new THREE.MeshPhysicalMaterial({
      color: 0xf0f5fa, transparent: true, opacity: 0.74,
      roughness: 0.04, metalness: 0.08, clearcoat: 1.0, envMap: envTex, envMapIntensity: 1.8, side: THREE.DoubleSide
    });
    const m = new THREE.Mesh(geo, mat);
    m.position.copy(globeRoot.position).addScaledVector(dir, GLOBE_R * (0.9 + Math.random() * 0.12));
    m.rotation.set(Math.random() * 6, Math.random() * 6, Math.random() * 6);
    glScene.add(m);
    const spd = 0.38 + Math.random() * 1.12;
    shards3D.push({
      mesh: m, vx: dir.x * spd + (Math.random() - 0.5) * 1.5,
      vy: dir.y * spd + 0.55,
      vz: dir.z * spd + (Math.random() - 0.5) * 1.5, rx: (Math.random() - 0.5) * 9, ry: (Math.random() - 0.5) * 9,
      life: 1.0, decay: 0.45 + Math.random() * 0.35
    });
  }
}

// ================= 6. 屏幕布局同步 =================
function updateLayout() {
  width = window.innerWidth; height = window.innerHeight;
  const fit = Math.max(13.45, 9.2 * height / Math.max(1, width));
  const wasAtDefault = Math.abs(orbit.targetRadius - DEFAULT_ORBIT.radius) < 0.02;
  DEFAULT_ORBIT.radius = fit;
  if (wasAtDefault) orbit.radius = orbit.targetRadius = fit;
  else orbit.targetRadius = Math.min(orbit.targetRadius, fit * 1.48);
  glCamera.aspect = width / Math.max(1, height);
  glCamera.updateProjectionMatrix();
  renderer.setSize(width, height, false);
  resizeCrystalImage(width, height);
  resizeStarfield();
  positionLyricTrack();

}


let audioCtx = null;
function ensureAudioContext() {
  if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  if (audioCtx.state === "suspended") audioCtx.resume();
}

function playBellTone(freq, durSec, volume = 0.13) {
  if (!audioCtx) return;
  const now = audioCtx.currentTime;
  const o1 = audioCtx.createOscillator(), o2 = audioCtx.createOscillator(), g = audioCtx.createGain();
  o1.type = "sine"; o2.type = "triangle"; o1.frequency.setValueAtTime(freq, now); o2.frequency.setValueAtTime(freq * 2, now);
  const g2 = audioCtx.createGain(); g2.gain.setValueAtTime(0.16, now);
  o2.connect(g2); g2.connect(g); o1.connect(g);
  g.gain.setValueAtTime(0.0001, now); g.gain.exponentialRampToValueAtTime(volume, now + 0.018); g.gain.exponentialRampToValueAtTime(0.0001, now + durSec * 2.1);
  g.connect(audioCtx.destination); o1.start(now); o2.start(now); o1.stop(now + durSec * 2.2); o2.stop(now + durSec * 2.2);
}
let time = 0, lastFrameTs = performance.now();
let isDragging = false, dragMoved = false, lastPX = 0, lastPY = 0;

function resetView() {
  if (finaleActive) {
    finaleYaw = 0;
    finalePitchOffset = 0;
    finaleZoom = 1;
    return;
  }
  orbit.targetTheta = DEFAULT_ORBIT.theta + Math.round((orbit.theta - DEFAULT_ORBIT.theta) / (2 * Math.PI)) * 2 * Math.PI;
  orbit.targetPhi = DEFAULT_ORBIT.phi;
  orbit.targetRadius = DEFAULT_ORBIT.radius;
  orbit.targetLookAtY = DEFAULT_ORBIT.lookAtY;
}

// 保留水晶球的触碰裂纹与舞台，终幕单独投影原版粒子树。
const glassStatus = document.getElementById("glass-status");
const touchRay = new THREE.Raycaster();
const glassBounds = new THREE.Sphere(globeRoot.position.clone(), GLOBE_R);
const glassHit = new THREE.Vector3();
const touchCracks = new THREE.Group();
glassShellGroup.add(touchCracks);
const touchCrackMaterial = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false,
  uniforms: { uWarmth: { value: 0 }, uPulse: { value: 0 } },
  vertexShader: `
    varying float vFacing;
    void main() {
      vec4 view = modelViewMatrix * vec4(position, 1.0);
      vFacing = dot(normalize(normalMatrix * normalize(position)), normalize(-view.xyz));
      gl_Position = projectionMatrix * view;
    }
  `,
  fragmentShader: `
    varying float vFacing;
    uniform float uWarmth;
    uniform float uPulse;
    void main() {
      if (vFacing < 0.0) discard;
      vec3 color = mix(vec3(0.53, 0.83, 1.0), vec3(1.0, 0.67, 0.27), uWarmth);
      gl_FragColor = vec4(color, smoothstep(0.0, 0.42, vFacing) * (0.6 + uPulse * 0.4));
    }
  `
});
let glassTouches = 0;
let touchAge = Infinity;
function syncGlassControls(message) {
  btnBreak.hidden = glassTouches === 3;
  btnReplay.hidden = glassTouches === 0;
  btnReplay.style.display = "";
  btnBreak.textContent = glassTouches ? `再次轻触（${glassTouches}/3）` : "轻触水晶球";
  glassStatus.textContent = message;
}
syncGlassControls("");

function addTouchCracks(hit) {
  const normal = globeRoot.worldToLocal(hit.clone()).normalize();
  const axis = new THREE.Vector3(Math.abs(normal.y) > 0.90 ? 1 : 0, Math.abs(normal.y) > 0.90 ? 0 : 1, 0);
  const tangent = axis.cross(normal).normalize();
  const bitangent = new THREE.Vector3().crossVectors(normal, tangent);
  const random = makeRng(2400 + glassTouches * 23);
  const branches = 2 + glassTouches;
  for (let i = 0; i < branches; i++) {
    const angle = i * Math.PI * 2 / branches + random() * 0.55;
    const direction = tangent.clone().multiplyScalar(Math.cos(angle)).addScaledVector(bitangent, Math.sin(angle));
    const across = new THREE.Vector3().crossVectors(normal, direction);
    const length = (0.16 + 0.075 * glassTouches) * (0.65 + random() * 0.65);
    const vertices = [normal.clone().multiplyScalar(GLOBE_R * 1.008)];
    for (let j = 1; j <= 5; j++) {
      vertices.push(normal.clone().addScaledVector(direction, length * j / 5)
        .addScaledVector(across, (random() - 0.5) * 0.065)
        .normalize().multiplyScalar(GLOBE_R * 1.008));
    }
    const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(vertices), touchCrackMaterial);
    line.geometry.setDrawRange(0, 2);
    line.renderOrder = 8;
    line.userData.touch = glassTouches;
    touchCracks.add(line);
  }
}

function touchGlass(clientX = width * 0.5, clientY = height * 0.46) {
  if (glassTouches === 3) return;
  touchRay.setFromCamera(new THREE.Vector2(2 * clientX / width - 1, 1 - 2 * clientY / height), glCamera);
  const point = touchRay.ray.intersectSphere(glassBounds, glassHit);
  if (!point) return;
  glassTouches++;
  if (glassTouches === 3) burstOrigin.set(clientX / width, clientY / height);
  touchAge = 0;
  addTouchCracks(point);
  clickGlowPulse = 0.36 + glassTouches * 0.15;
  snowSwirlBoost = reducedMotion ? 0 : 0.3 + glassTouches * 0.14;
  // 轻触水晶球不再播放提示音，只保留冰纹与微光反馈。
  syncGlassControls(["", "冰纹初现", "冰纹正在蔓延", "星尘正在聚拢"][glassTouches]);
  if (glassTouches === 3) {
    beginStarfield();
    openingTrack.pause();
    startFinaleFade();
    playStageTrack(finaleTrack);
  }
}

function updateGlassExperience(dt) {
  touchAge += dt;
  if (glassTouches === 0) return;
  touchCrackMaterial.uniforms.uWarmth.value = (glassTouches - 1) * 0.34;
  touchCrackMaterial.uniforms.uPulse.value = Math.exp(-touchAge * 1.8);
  touchCracks.children.forEach(line => {
    line.geometry.setDrawRange(0, line.userData.touch === glassTouches ? Math.min(6, 2 + Math.floor(touchAge * 25)) : 6);
  });
}

function resetGlassExperience() {
  glassTouches = 0;
  touchAge = Infinity;
  glassShellGroup.visible = true;
  while (touchCracks.children.length) {
    const line = touchCracks.children[0];
    line.geometry.dispose();
    touchCracks.remove(line);
  }
  resetStarfield();
  globeRoot.visible = true;
  snowGroundGroup.visible = true;
  renderer.shadowMap.needsUpdate = true;
  clickGlowPulse = 0;
  snowSwirlBoost = 0;
  shards3D.forEach(releaseGlassShard);
  shards3D.length = 0;
  resetView();
  syncGlassControls("");
  btnBreak.focus();
}

// 终幕采用原版星海树的粒子结构，以 WebGL 冬夜作为同一幕的背景。
const starfieldCanvas = document.getElementById("starfield-canvas");
const starfieldLyrics = document.getElementById("starfield-lyrics");
const lyricTrack = document.getElementById("lyric-track");
const lyricPairs = Array.from(lyricTrack.querySelectorAll(".lyric-pair"));
const lyricCard = document.getElementById("lyric-card");
const cardEnvelope = document.getElementById("card-envelope");
const cardClose = document.getElementById("card-close");
let letterBurst = null, letterShown = false;
const openingTrack = document.getElementById("opening-track");
const finaleTrack = document.getElementById("finale-track");
// 前后两段音乐共用同一音量基准，避免观感上的忽大忽小。
const MUSIC_VOLUME = 0.88;
openingTrack.volume = MUSIC_VOLUME;
finaleTrack.volume = MUSIC_VOLUME;
// 打碎水晶球后终曲从极弱渐强，直到圣诞树完全成形才回到正常音量。
let finaleFadeStart = 0;
function startFinaleFade() {
  finaleFadeStart = performance.now();
  finaleTrack.volume = 0.018;
}
function updateFinaleFade() {
  if (!finaleFadeStart) return;
  const p = Math.min(1, (performance.now() - finaleFadeStart) / 4900);
  const e = p * p * (3 - 2 * p);
  finaleTrack.volume = MUSIC_VOLUME * (0.02 + 0.98 * e);
  if (p >= 1) finaleFadeStart = 0;
}
// 开始时间由后台脚本参数写入 CFG（命令行 --opening-start / --finale-start）。
const OPENING_START = Number(CFG.opening_source_start) || 0;
const FINALE_START = Number(CFG.finale_source_start) || 0;
function seekFinaleToStart() {
  const apply = () => {
    try { if (Math.abs(finaleTrack.currentTime - FINALE_START) > 0.4) finaleTrack.currentTime = FINALE_START; } catch (_) {}
  };
  if (finaleTrack.readyState >= 1) apply();
  else finaleTrack.addEventListener("loadedmetadata", apply, { once: true });
}
// 水晶球阶段在统一音量基准上再提高 50%，经压缩器防止削波。
let openingGain = null;
function boostOpeningAudio() {
  if (openingGain || !(window.AudioContext || window.webkitAudioContext)) return;
  ensureAudioContext();
  try {
    const source = audioCtx.createMediaElementSource(openingTrack);
    const gain = audioCtx.createGain();
    gain.gain.value = 1.5;
    const compressor = audioCtx.createDynamicsCompressor();
    compressor.threshold.value = -6;
    compressor.knee.value = 10;
    compressor.ratio.value = 4;
    compressor.attack.value = 0.01;
    compressor.release.value = 0.25;
    source.connect(gain);
    gain.connect(compressor);
    compressor.connect(audioCtx.destination);
    openingGain = gain;
  } catch (_) { /* 浏览器不支持时保持原音量 */ }
}
const shatterPlate = document.getElementById("shatter-plate");
const shatterPlateContext = shatterPlate.getContext("2d");
const ctx = starfieldCanvas.getContext("2d");
const treeLayer = document.createElement("canvas");
const tctx = treeLayer.getContext("2d");
const bloomCanvas = document.createElement("canvas");
const bctx = bloomCanvas.getContext("2d");
let K = 1, groundY = 0;
const burstOrigin = new THREE.Vector2(0.5, 0.45);
let finaleActive = false;
let treeTime = 0, finaleOpeningPhi = 0;
let finaleYaw = 0, finalePitchOffset = 0, finaleZoom = 1;
let fireworkIndex = 0, nextEncore = 8.2;
const glassStardust = [];
const gesturePanel = document.getElementById("gesture-panel");
const gestureFrame = document.getElementById("gesture-frame");
const gestureVideo = document.getElementById("gesture-video");
const gestureCharge = document.getElementById("gesture-charge");
const gestureFeedback = document.getElementById("gesture-feedback");
const cameraGesture = {
  generation: 0, starting: false, stream: null, recognizer: null,
  lastVideoTime: -1, nextSample: 0, lastSeen: -Infinity,
  candidate: "", candidateSince: 0, armedUntil: 0, lastLaunch: -Infinity,
  x: 0.5, y: 0.5
};
const visionBase = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.22-rc.20250304";
const gestureModel = "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task";
let localGestureScript;

function loadLocalGestureScript() {
  if (!localGestureScript) {
    localGestureScript = new Promise(resolve => {
      const script = document.createElement("script");
      script.src = "hand-fireworks-runtime.js";
      script.onload = () => resolve(window.loadCrystalHandRuntime);
      script.onerror = () => { script.remove(); resolve(null); };
      document.head.appendChild(script);
    });
  }
  return localGestureScript;
}

async function createFireworkRecognizer() {
  const options = {
    runningMode: "VIDEO", numHands: 1,
    minHandDetectionConfidence: 0.46, minHandPresenceConfidence: 0.47, minTrackingConfidence: 0.45
  };
  if (__HAS_LOCAL_HAND_RUNTIME__) {
    const loadRuntime = await loadLocalGestureScript();
    if (loadRuntime) {
      const { recognizer, files, model } = await loadRuntime();
      return recognizer.createFromOptions(files, {
        ...options, baseOptions: { modelAssetBuffer: model, delegate: "CPU" }
      });
    }
  }
  const { FilesetResolver, GestureRecognizer } = await import(visionBase + "/vision_bundle.mjs");
  const files = await FilesetResolver.forVisionTasks(visionBase + "/wasm");
  return GestureRecognizer.createFromOptions(files, {
    ...options, baseOptions: { modelAssetPath: gestureModel, delegate: "CPU" }
  });
}

function showGestureFeedback(message) {
  gesturePanel.hidden = !message;
  if (gestureFeedback.textContent !== message) gestureFeedback.textContent = message;
}

function syncGestureControl() {
  const active = cameraGesture.starting || Boolean(cameraGesture.stream);
  btnGesture.hidden = !finaleActive;
  btnGesture.setAttribute("aria-pressed", String(active));
  btnGesture.classList.toggle("active", active);
  btnGesture.textContent = active ? "关闭摄像头" : "手势烟花";
}

function stopGestureCamera(message = "") {
  const camera = cameraGesture;
  camera.generation++;
  camera.starting = false;
  const stream = camera.stream, recognizer = camera.recognizer;
  camera.stream = camera.recognizer = null;
  if (stream) stream.getTracks().forEach(track => track.stop());
  if (recognizer) recognizer.close();
  gestureVideo.pause();
  gestureVideo.srcObject = null;
  gestureFrame.hidden = gestureCharge.hidden = true;
  camera.lastVideoTime = -1;
  camera.nextSample = 0;
  camera.lastSeen = camera.lastLaunch = -Infinity;
  camera.candidate = "";
  camera.armedUntil = 0;
  showGestureFeedback(message);
  syncGestureControl();
}

async function startGestureCamera() {
  if (!finaleActive) return;
  if (!navigator.mediaDevices?.getUserMedia) {
    showGestureFeedback("这里无法打开摄像头，请在 Chrome 或 Edge 中打开网页。");
    return;
  }
  const camera = cameraGesture;
  const generation = ++camera.generation;
  camera.starting = true;
  syncGestureControl();
  showGestureFeedback("请允许使用摄像头");
  let stage = "camera";
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "user", width: { ideal: 320 }, height: { ideal: 240 }, frameRate: { ideal: 20, max: 30 } },
      audio: false
    });
    if (generation !== camera.generation) {
      stream.getTracks().forEach(track => track.stop());
      return;
    }
    camera.stream = stream;
    for (const track of stream.getVideoTracks()) {
      track.addEventListener("ended", () => {
        if (generation === camera.generation) stopGestureCamera("摄像头已断开");
      }, { once: true });
    }
    gestureVideo.srcObject = stream;
    await gestureVideo.play();
    if (generation !== camera.generation) return;
    stage = "model";
    showGestureFeedback("正在加载手势识别…");
    const recognizer = await createFireworkRecognizer();
    if (generation !== camera.generation) {
      recognizer.close();
      return;
    }
    camera.recognizer = recognizer;
    camera.starting = false;
    gestureFrame.style.aspectRatio = `${gestureVideo.videoWidth} / ${gestureVideo.videoHeight}`;
    gestureFrame.hidden = false;
    showGestureFeedback("握拳蓄光，再张开手掌");
    syncGestureControl();
  } catch (error) {
    if (generation !== camera.generation) return;
    const message = stage === "model" ? "手势识别加载失败，请保留同目录的识别文件后重试。"
      : error.name === "NotAllowedError" ? "摄像头权限未开启"
      : error.name === "NotFoundError" ? "未找到摄像头"
      : "摄像头暂时无法使用";
    stopGestureCamera(message);
  }
}

function launchFromPalm(x, y) {
  const frame = gestureFrame.getBoundingClientRect();
  const origin = { x: frame.left + x * frame.width, y: frame.top + y * frame.height };
  const targetX = width * (0.42 + x * 0.43);
  const targetY = Math.min(height * (0.14 + y * 0.20), origin.y - 30);
  launchGrandFirework(targetX, Math.max(28, targetY), 0, { ...origin, crown: true });
  if (!reducedMotion) {
    const spread = Math.min(width * 0.18, height * 0.27);
    launchGrandFirework(Math.max(width * 0.15, targetX - spread), Math.max(26, targetY + height * 0.10), 2, { ...origin, delay: 0.09 });
    launchGrandFirework(Math.min(width * 0.91, targetX + spread * 0.83), Math.max(24, targetY - height * 0.065), 3, { ...origin, delay: 0.18 });
  }
  const random = makeRng(Math.round(performance.now()));
  for (let i = 0; i < (reducedMotion ? 12 : 42); i++) {
    const angle = random() * Math.PI * 2;
    const speed = 35 + random() * 117;
    risingSparks.push({
      x: origin.x, y: origin.y, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed - 54,
      age: 0, life: 0.29 + random() * 0.32, size: 2 + random() * 3.8,
      seed: angle, sprite: colorTarget === 1
        ? (i % 3 ? SPRITES.petalPink : SPRITES.blush)
        : (i % 3 ? SPRITES.iceWhite : SPRITES.mintGreen)
    });
  }
}

function updateFireworkGesture(result, now) {
  const camera = cameraGesture;
  const landmarks = result.landmarks[0];
  if (!landmarks) {
    camera.candidate = "";
    gestureCharge.hidden = true;
    if (now - camera.lastSeen > 550) {
      camera.armedUntil = 0;
      showGestureFeedback("请把一只手放进画面");
    }
    return;
  }
  const palm = [0, 5, 9, 13, 17];
  const x = 1 - palm.reduce((sum, i) => sum + landmarks[i].x, 0) / palm.length;
  const y = palm.reduce((sum, i) => sum + landmarks[i].y, 0) / palm.length;
  const blend = now - camera.lastSeen > 550 ? 1 : 0.61;
  camera.x = THREE.MathUtils.clamp(THREE.MathUtils.lerp(camera.x, x, blend), 0.05, 0.95);
  camera.y = THREE.MathUtils.clamp(THREE.MathUtils.lerp(camera.y, y, blend), 0.05, 0.95);
  camera.lastSeen = now;
  const top = result.gestures[0]?.[0];
  const gesture = top?.score >= 0.48 ? top.categoryName : "";
  if (gesture !== camera.candidate) {
    camera.candidate = gesture;
    camera.candidateSince = now;
  }
  if (now - camera.candidateSince >= 52 || top?.score >= 0.86) {
    if (gesture === "Closed_Fist") camera.armedUntil = now + 4200;
    if (gesture === "Open_Palm" && now < camera.armedUntil && now - camera.lastLaunch >= 500) {
      launchFromPalm(camera.x, camera.y);
      camera.armedUntil = 0;
      camera.lastLaunch = now;
    }
  }
  const armed = now < camera.armedUntil;
  gestureCharge.hidden = false;
  gestureCharge.style.left = `${camera.x * 100}%`;
  gestureCharge.style.top = `${camera.y * 100}%`;
  gestureCharge.classList.toggle("armed", armed);
  showGestureFeedback(armed ? "蓄光成功，张开手掌" : now - camera.lastLaunch < 1100 ? "烟花已升空" : "握拳蓄光，再张开手掌");
}

function sampleGestureCamera(now) {
  const camera = cameraGesture;
  if (!camera.recognizer || document.hidden || now < camera.nextSample ||
      gestureVideo.readyState < 2 || camera.lastVideoTime === gestureVideo.currentTime) return;
  camera.nextSample = now + 60;
  camera.lastVideoTime = gestureVideo.currentTime;
  try {
    updateFireworkGesture(camera.recognizer.recognizeForVideo(gestureVideo, now), now);
  } catch (error) {
    stopGestureCamera("手势识别中断，自动烟花已恢复。");
  }
}

btnGesture.addEventListener("click", () => {
  if (cameraGesture.starting || cameraGesture.stream) stopGestureCamera();
  else startGestureCamera();
});
window.addEventListener("pagehide", () => stopGestureCamera());
let activeLyric = -1;
let playbackVersion = 0;
let openingNeedsGesture = false;
// Christmas List 逐句高亮时间点（原音频绝对秒数，终曲从第 44 秒开始）。
const lyricCues = [
  // 首段按反馈整体提前 1.5 秒，与终曲起播后的听感对齐。
  [42.32, 0], [46.37, 1], [50.42, 2], [54.47, 3],
  [60.17, 4], [63.79, 5], [67.40, 6], [75.10, 7],
  [79.46, 8], [81.95, 9], [86.31, 10], [90.68, 11],
  [93.79, 12], [98.15, 13], [103.76, 14], [106.25, 15],
  [111.24, 16], [115.60, 17], [119.34, 18], [123.07, 19],
  [126.81, 20], [135.36, 21], [139.76, 22], [142.20, 23],
  [145.14, 24], [149.05, 25], [152.47, 26], [159.66, 27],
  [162.99, 28], [165.96, 29], [170.46, 30], [174.39, 31],
  [180.49, 32], [183.97, 33], [187.44, 34], [190.91, 35]
];
const fireworkCues = [
  [1.28, 0.91, 0.25, 0],
  [2.13, 0.16, 0.22, 1],
  [2.96, 0.84, 0.23, 4],
  [3.21, 0.30, 0.14, 2],
  [3.61, 0.96, 0.34, 3],
  [4.08, 0.10, 0.35, 0],
  [4.65, 0.78, 0.24, 2]
];

function resizeStarfield() {
  const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
  starfieldCanvas.width = Math.round(width * dpr);
  starfieldCanvas.height = Math.round(height * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  treeLayer.width = width;
  treeLayer.height = height;
  bloomCanvas.width = Math.max(1, Math.round(width / 5));
  bloomCanvas.height = Math.max(1, Math.round(height / 5));
  K = Math.min(height * 0.65, width * (width <= 720 ? 0.72 : 0.51)) / TR_H;
  groundY = height * 0.81;
}

function positionLyricTrack() {
  if (activeLyric < 0) return;
  const pair = lyricPairs[activeLyric];
  if (!pair) return;
  const offset = pair.offsetTop + pair.offsetHeight / 2 - starfieldLyrics.clientHeight / 2;
  lyricTrack.style.transform = `translate3d(0, ${-offset}px, 0)`;
}

// “With you here next to me” 出现时，一束螺旋上升的粒子汇聚成封闭的圣诞信封。
function triggerLetter() {
  if (letterShown || letterBurst) return;
  letterShown = true;
  lyricCard.classList.remove("visible", "open");
  lyricCard.setAttribute("aria-hidden", "true");
  cardEnvelope.setAttribute("aria-expanded", "false");
  const w = Math.min(width * 0.40, 340), h = Math.min(height * 0.26, 210);
  const rng = makeRng(1225);
  const count = reducedMotion ? 90 : 340;
  const targets = [];
  for (let i = 0; i < count; i++) {
    // 粒子填满信封矩形与上方三角封盖，而不是只围出一个框。
    let tx = (rng() - 0.5) * w;
    let ty = (rng() - 0.5) * h;
    if (ty < -h * 0.12) {
      const limit = ((ty + h / 2) / (h * 0.38)) * (w / 2);
      if (Math.abs(tx) > limit) tx *= limit / Math.abs(tx);
    }
    targets.push({
      tx, ty,
      ax: (rng() - 0.5) * width * 0.34,
      ay: height * 0.16 + rng() * height * 0.24,
      spin: rng() * Math.PI * 2,
      size: 2.4 + rng() * (i % 13 === 0 ? 8 : 4.2),
      sprite: i % 9 === 0 ? SPRITES.iceWhite : (i % 3 === 0 ? SPRITES.skyBlue : SPRITES.teal)
    });
  }
  letterBurst = { elapsed: 0, targets, revealed: false };
}
function updateLetterBurst(dt) {
  if (!letterBurst) return;
  letterBurst.elapsed += dt;
  const t = letterBurst.elapsed;
  if (t >= 1.55 && !letterBurst.revealed) {
    letterBurst.revealed = true;
    lyricCard.classList.add("visible");
    lyricCard.setAttribute("aria-hidden", "false");
  }
  if (t >= 4.5) letterBurst = null;
}
function drawLetterBurst() {
  if (!letterBurst || letterBurst.elapsed > 3.4) return;
  const t = letterBurst.elapsed;
  const rise = smooth01(Math.min(1, t / 1.55));
  const conv = smooth01(Math.min(1, t / 1.55));
  const fade = t < 1.55 ? 1 : Math.max(0, 1 - (t - 1.55) / 1.3);
  const cx = width * 0.5, cy = height * 0.5;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  for (let i = letterBurst.targets.length - 1; i >= 0; i--) {
    const p = letterBurst.targets[i];
    const sx = cx + p.ax + Math.sin(p.spin + t * 3.2) * 26 * (1 - rise);
    const sy = cy + p.ay - rise * height * 0.30;
    const x = THREE.MathUtils.lerp(sx, cx + p.tx, conv);
    const y = THREE.MathUtils.lerp(sy, cy + p.ty, conv);
    const size = p.size * Math.min(1.25, K) * (0.65 + 0.5 * rise);
    const twinkle = 0.5 + 0.5 * Math.sin(p.spin * 3 + t * 5);
    ctx.globalAlpha = fade * (0.3 + 0.6 * twinkle);
    ctx.drawImage(p.sprite, x - size, y - size, size * 2, size * 2);
  }
  ctx.restore();
  ctx.globalAlpha = 1;
}
function openCard() {
  if (!lyricCard.classList.contains("visible") || lyricCard.classList.contains("open")) return;
  lyricCard.classList.add("open");
  cardEnvelope.setAttribute("aria-expanded", "true");
}
function closeCard() {
  lyricCard.classList.remove("visible", "open");
  lyricCard.setAttribute("aria-hidden", "true");
  cardEnvelope.setAttribute("aria-expanded", "false");
}
cardEnvelope.addEventListener("click", openCard);
cardEnvelope.addEventListener("keydown", event => {
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    openCard();
  }
});
cardClose.addEventListener("click", closeCard);

function syncLyrics() {
  const seconds = CFG.audio_source_start + finaleTrack.currentTime;
  let nextLyric = -1;
  if (finaleActive && treeTime >= 0.40 && !finaleTrack.ended && !finaleTrack.error && finaleTrack.currentTime > 0) {
    for (const [cueAt, line] of lyricCues) {
      if (cueAt > seconds) break;
      nextLyric = line;
    }
  }
  if (nextLyric === activeLyric) return;
  if ((nextLyric === 6 || nextLyric === 35) && !letterShown) triggerLetter();
  if (activeLyric >= 0 && lyricPairs[activeLyric]) lyricPairs[activeLyric].removeAttribute("aria-current");
  activeLyric = nextLyric;
  starfieldLyrics.classList.toggle("visible", activeLyric >= 0);
  starfieldLyrics.setAttribute("aria-hidden", String(activeLyric < 0));
  if (activeLyric >= 0 && lyricPairs[activeLyric]) {
    lyricPairs[activeLyric].setAttribute("aria-current", "true");
    positionLyricTrack();
  }
}

function syncMusicControl() {
  const track = finaleActive ? finaleTrack : openingTrack;
  // 开场音乐打开即自动播放，因此观赏阶段不再显示音乐按钮。
  btnMusic.hidden = !finaleActive;
  btnMusic.disabled = Boolean(track.error);
  btnMusic.textContent = track.error ? "音乐无法播放"
    : track.ended ? "重播音乐"
    : track.paused ? (finaleActive ? "播放音乐" : "播放开场音乐") : "暂停音乐";
}

function playStageTrack(track) {
  if (track === finaleTrack) {
    if (track.ended || track.currentTime < FINALE_START) seekFinaleToStart();
  } else if (track.ended && !OPENING_START) {
    track.currentTime = 0;
  } else if (OPENING_START) {
    const apply = () => {
      try { if (Math.abs(track.currentTime - OPENING_START) > 0.4) track.currentTime = OPENING_START; } catch (_) {}
    };
    if (track.readyState >= 1) apply();
    else track.addEventListener("loadedmetadata", apply, { once: true });
  }
  if (track === openingTrack) {
    openingNeedsGesture = false;
    boostOpeningAudio();
  }
  const version = ++playbackVersion;
  track.play().catch(error => {
    if (version !== playbackVersion) return;
    if (track === openingTrack && !finaleActive) openingNeedsGesture = error.name === "NotAllowedError";
    syncMusicControl();
  });
  syncMusicControl();
}

for (const event of ["play", "pause", "error", "playing"]) {
  openingTrack.addEventListener(event, syncMusicControl);
}
for (const event of ["play", "pause", "ended", "error", "timeupdate", "seeked"]) {
  finaleTrack.addEventListener(event, () => {
    syncMusicControl();
    syncLyrics();
  });
}

btnMusic.addEventListener("click", () => {
  const track = finaleActive ? finaleTrack : openingTrack;
  if (track.paused || track.ended) playStageTrack(track);
  else track.pause();
});

window.addEventListener("click", event => {
  if (audioCtx && audioCtx.state === "suspended") audioCtx.resume().catch(() => {});
  if (event.isTrusted && !finaleActive && openingNeedsGesture && event.target !== btnMusic) {
    playStageTrack(openingTrack);
  }
});

function beginStarfield() {
  finaleActive = true;
  syncGestureControl();
  finaleOpeningPhi = orbit.phi;
  treeTime = 0;
  glassShellGroup.visible = false;
  spawn3DGlassShards();
  document.body.classList.add("starfield-finale");
  starfieldCanvas.hidden = false;

  const random = makeRng(241225);
  const count = reducedMotion ? 46 : isMobileDevice ? 190 : 320;
  for (let i = 0; i < count; i++) {
    const theta = random() * Math.PI * 2;
    const radius = 0.10 + random() * 0.22;
    glassStardust.push({
      dx: Math.cos(theta) * radius,
      dy: Math.sin(theta) * radius,
      travel: 0.60 + random() * 0.88,
      settle: (random() - 0.5) * 0.29,
      size: 1.6 + random() * (i % 12 === 0 ? 7 : 2.7),
      sprite: [SPRITES.iceWhite, SPRITES.skyBlue, SPRITES.teal, SPRITES.mintGreen][i % 4]
    });
  }
}

function drawGlassStardust(grounding) {
  if (!grounding || treeTime > 1.56) return;
  const scale = Math.min(width, height);
  const originX = burstOrigin.x * width, originY = burstOrigin.y * height;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  for (const particle of glassStardust) {
    const t = Math.min(1, treeTime / particle.travel);
    if (t >= 1) continue;
    const expansion = Math.sin(Math.PI * Math.min(1, t * 0.98));
    const drift = smooth01((t - 0.19) / 0.81);
    const x = THREE.MathUtils.lerp(originX, grounding[0] + particle.settle * scale, drift) + particle.dx * scale * expansion;
    const y = THREE.MathUtils.lerp(originY, grounding[1], drift) + particle.dy * scale * expansion;
    const size = particle.size * (1 - 0.46 * t);
    ctx.globalAlpha = (1 - t) * (reducedMotion ? 0.63 : 0.94);
    ctx.drawImage(particle.sprite, x - size, y - size, size * 2, size * 2);
  }
  ctx.restore();
}

function drawStarfieldFinale(dt) {
  const previous = treeTime;
  treeTime += dt;
  if (globeRoot.visible) {
    // 只截取破球首帧，随后把微缩雪景淡入真实的冬夜背景。
    shatterPlate.width = glCanvas.width;
    shatterPlate.height = glCanvas.height;
    shatterPlateContext.drawImage(glCanvas, 0, 0);
    shatterPlate.hidden = false;
    globeRoot.visible = false;
    renderer.shadowMap.needsUpdate = true;
  }
  const plateFade = 1 - smooth01(treeTime / (reducedMotion ? 0.23 : 0.66));
  shatterPlate.style.opacity = plateFade;
  if (plateFade === 0 && !shatterPlate.hidden) {
    shatterPlate.hidden = true;
    shatterPlate.width = shatterPlate.height = 1;
  }
  if (treeTime >= 0.70) snowGroundGroup.visible = false;
  if (globeAutoRotate && !isDragging && !giftLetter.open && !giftGroup.contains(document.activeElement)) {
    finaleYaw += dt * CFG.auto_spin * smooth01(treeTime / 2.1);
  }

  if (CFG.show_tree_gifts) {
    if (previous < CFG.t_impact && treeTime >= CFG.t_impact) {
      giftGroup.hidden = false;
      syncGlassControls("点开树上的礼物，拆一封圣诞来信");
    } else if (previous < CFG.t_impact + 7 && treeTime >= CFG.t_impact + 7) {
      syncGlassControls("");
    }
  }
  syncLyrics();

  ctx.clearRect(0, 0, width, height);
  while (fireworkIndex < fireworkCues.length && treeTime >= fireworkCues[fireworkIndex][0]) {
    const [time, x, y, style] = fireworkCues[fireworkIndex++];
    if (!cameraGesture.recognizer && (!reducedMotion || fireworkIndex % 2 !== 0)) {
      launchGrandFirework(width * x, height * y, style);
    }
  }
  if (!reducedMotion && treeTime >= nextEncore) {
    const right = Math.round(nextEncore) % 2 === 0;
    if (!cameraGesture.recognizer) launchGrandFirework(width * (right ? 0.88 : 0.16), height * 0.20, right ? 4 : 1);
    nextEncore += 4.7;
  }
  drawGrandFireworksOnOverlay(dt);
  drawVortexCrystalTree();
  updateLetterBurst(dt);
  drawLetterBurst();
}

function resetStarfield() {
  const returningFromFinale = finaleActive;
  finaleActive = false;
  stopGestureCamera();
  if (giftLetter.open) giftLetter.close();
  giftGroup.hidden = true;
  letterBurst = null;
  letterShown = false;
  lyricCard.classList.remove("visible", "open");
  lyricCard.setAttribute("aria-hidden", "true");
  cardEnvelope.setAttribute("aria-expanded", "false");
  playbackVersion++;
  finaleTrack.pause();
  finaleFadeStart = 0;
  finaleTrack.volume = MUSIC_VOLUME;
  if (finaleTrack.readyState > 0) finaleTrack.currentTime = 0;
  syncMusicControl();
  syncLyrics();
  lyricTrack.style.transform = "";
  treeTime = 0;
  finaleYaw = finalePitchOffset = 0;
  finaleZoom = 1;
  fireworkIndex = 0;
  nextEncore = 8.2;
  glassStardust.length = 0;
  grandRockets.length = 0;
  risingSparks.length = 0;
  grandFwParticles.length = 0;
  skyGlowFlashes.length = 0;
  ctx.clearRect(0, 0, width, height);
  starfieldCanvas.hidden = true;
  shatterPlate.hidden = true;
  shatterPlate.width = shatterPlate.height = 1;
  document.body.classList.remove("starfield-finale");
  if (returningFromFinale) {
    openingTrack.currentTime = 0;
    playStageTrack(openingTrack);
  }
}

const WHITE = [
  [255, 255, 255], [238, 252, 255], [206, 244, 252], [176, 232, 247], [146, 212, 240]
];
const TEAL = [
  [188, 255, 246], [140, 246, 236], [96, 226, 216], [60, 196, 192], [36, 152, 156]
];
const PINK_WHITE = [
  [255, 246, 252], [255, 236, 248], [255, 220, 242], [255, 202, 233], [255, 182, 222]
];
const PINK_ROSE = [
  [255, 182, 222], [255, 158, 208], [255, 132, 193], [247, 108, 177], [231, 82, 156]
];
const PALETTE = [...WHITE, ...TEAL];
const PINK_PALETTE = [...PINK_WHITE, ...PINK_ROSE];
const DEPTH_BINS = 6;
const COLOR_LEVELS = 7; // 0 = 冰蓝原色，6 = 完全粉红
const BUCKET_COUNT = PALETTE.length * DEPTH_BINS * COLOR_LEVELS;
const bucketOf = (ci, di, level) => (ci * DEPTH_BINS + di) * COLOR_LEVELS + level;

// 颜色变换状态：0 冰蓝 / 1 粉红。两个方向都始终由底部向上推进。
let colorTarget = 0, colorFrom = 0, colorT = 0, colorProgress = 1, colorWave = null;
function updateColorTransition(dt) {
  if (!colorWave) return;
  colorWave.elapsed += dt;
  const p = Math.min(1, colorWave.elapsed / colorWave.duration);
  colorProgress = p * p * (3 - 2 * p);
  colorT = colorFrom + (colorTarget - colorFrom) * colorProgress;
  if (p >= 1) colorWave = null;
}
function setTreeColor(mode) {
  colorFrom = colorT;
  colorTarget = mode === "pink" ? 1 : 0;
  colorProgress = 0;
  colorWave = { elapsed: 0, duration: 3.4, pink: colorTarget === 1 };
  btnColorIce.classList.toggle("active", colorTarget === 0);
  btnColorPink.classList.toggle("active", colorTarget === 1);
  btnColorIce.setAttribute("aria-pressed", String(colorTarget === 0));
  btnColorPink.setAttribute("aria-pressed", String(colorTarget === 1));
  recolorFireworks(colorTarget === 1);
  glassStatus.textContent = colorTarget === 1
    ? "粉红粒子束正沿螺旋自下而上漫过圣诞树，再点一次可还原"
    : "冰蓝粒子束正沿螺旋自下而上回到圣诞树";
}
function drawColorWave(project) {
  if (!colorWave || !finaleActive) return;
  const p = colorProgress;
  const main = colorWave.pink ? SPRITES.blush : SPRITES.mintGreen;
  const accent = colorWave.pink ? SPRITES.petalPink : SPRITES.iceWhite;
  const count = reducedMotion ? 320 : 1500;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  // 每颗微尘有自己的黄金角散布与漂浮速度，离开光束后向外辐射、明灭不定。
  for (let i = count - 1; i >= 0; i--) {
    const seed = i * 0.61803398875;
    const jitter = seed - Math.floor(seed);
    const lag = (i / count) * 0.26 + jitter * 0.024;
    const phase = Math.max(0, p - lag);
    const h = Math.min(1.06, phase / 0.82);
    if (h < 0 || h > 1.06) continue;
    const age = Math.min(1, Math.max(0, (p - phase) / 0.26));
    const ang = phase * 3 * Math.PI * 2 + jitter * 1.15 + Math.sin(seed * 9.7) * 0.22;
    const beamR = TR_R * Math.pow(Math.max(0, 1 - Math.min(1, h)), 1.05);
    const spread = TR_R * (0.06 + age * age * (0.95 + jitter * 1.15));
    const r = beamR + spread * (0.35 + 0.65 * Math.abs(Math.sin(seed * 7.3)));
    const drift = Math.sin(seed * 13.7 + p * 4.2) * (0.03 + age * 0.075) * TR_H;
    const pt = project(Math.cos(ang) * r, h * TR_H + drift, Math.sin(ang) * r);
    if (!pt) continue;
    const size = (i % 13 === 0 ? 8.4 : 2.4 + jitter * 5.2) * Math.min(1.3, K) * (0.72 + age * 0.65);
    const twinkle = 0.5 + 0.5 * Math.sin(seed * 21.3 + p * 16);
    ctx.globalAlpha = (1 - i / count) * (0.12 + 0.34 * (1 - age * 0.72)) * twinkle;
    ctx.drawImage(i % 7 === 0 ? accent : main, pt[0] - size, pt[1] - size, size * 2, size * 2);
  }
  // 光束头部改为柔和的散射光雾，不再是一颗过亮的点。
  const headH = Math.min(1.02, p / 0.82);
  const headAng = p * 3 * Math.PI * 2;
  const headR = TR_R * Math.pow(Math.max(0, 1 - Math.min(1, headH)), 1.05);
  const head = project(Math.cos(headAng) * headR, headH * TR_H, Math.sin(headAng) * headR);
  if (head) {
    const glow = 40 * Math.min(1.25, K), core = 13 * Math.min(1.25, K);
    ctx.globalAlpha = 0.11;
    ctx.drawImage(main, head[0] - glow, head[1] - glow, glow * 2, glow * 2);
    ctx.globalAlpha = 0.22;
    ctx.drawImage(main, head[0] - core, head[1] - core, core * 2, core * 2);
  }
  ctx.restore();
}

const BUCKET_STYLES = new Array(BUCKET_COUNT);
const BUCKETS = new Array(BUCKET_COUNT);
const BUCKET_LEN = new Int32Array(BUCKET_COUNT);
for (let ci = 0; ci < PALETTE.length; ci++) {
  for (let di = 0; di < DEPTH_BINS; di++) {
    const shade = 0.28 + (di / (DEPTH_BINS - 1)) * 0.72;
    for (let lv = 0; lv < COLOR_LEVELS; lv++) {
      const mix = lv / (COLOR_LEVELS - 1);
      const idx = bucketOf(ci, di, lv);
      const r = THREE.MathUtils.lerp(PALETTE[ci][0], PINK_PALETTE[ci][0], mix);
      const g = THREE.MathUtils.lerp(PALETTE[ci][1], PINK_PALETTE[ci][1], mix);
      const b = THREE.MathUtils.lerp(PALETTE[ci][2], PINK_PALETTE[ci][2], mix);
      BUCKET_STYLES[idx] = `rgb(${Math.round(r * shade)},${Math.round(g * shade)},${Math.round(b * shade)})`;
      BUCKETS[idx] = new Float32Array(6000);
    }
  }
}

function pushBucket(bIdx, x, y, d) {
  let len = BUCKET_LEN[bIdx];
  let arr = BUCKETS[bIdx];
  if (len + 3 >= arr.length) {
    const grown = new Float32Array(arr.length * 2);
    grown.set(arr);
    BUCKETS[bIdx] = arr = grown;
  }
  arr[len] = x; arr[len + 1] = y; arr[len + 2] = d;
  BUCKET_LEN[bIdx] = len + 3;
}

const TR_H = 445.0;
const TR_R = 176.0;
const giftGroup = document.getElementById("tree-gifts");
const giftLetter = document.getElementById("gift-letter");
const giftLetterTitle = document.getElementById("gift-letter-title");
const giftLetterBody = document.getElementById("gift-letter-body");
const treeGiftData = CFG.show_tree_gifts ? [
  { height: .23, angle: 3.86, color: "#a34255", title: "愿你平安", message: "愿你的冬夜有一盏为你亮着的灯。忙过了这一年，记得留一点时间给自己，好好吃饭，好好睡觉。" },
  { height: .34, angle: 5.48, color: "#2a8c83", title: "愿你被惦记", message: "愿你说过的小事有人记得，途中的风景有人想和你分享。也愿你想念的人，恰好也想见你。" },
  { height: .48, angle: 4.10, color: "#aa7230", title: "愿你常有小惊喜", message: "愿你在平常的日子里，也有突然想笑的时候。喜欢的歌刚好响起，期待的事悄悄有了回音。" },
  { height: .60, angle: 5.54, color: "#466aa9", title: "愿你有重新开始的勇气", message: "如果今年有些事没有如愿，就让它们留在这一场雪里。等天亮了，按自己的步子，再出发一次。" },
  { height: .73, angle: 4.22, color: "#86599e", title: "愿下一年也有光", message: "把这一颗小小的星星送给你。愿明年此时，你想起今天，能轻轻地说一句，我又好好过了一年。" }
] : [];
const treeGifts = treeGiftData.map(gift => {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "tree-gift";
  button.setAttribute("aria-label", `拆开礼物，${gift.title}`);
  button.setAttribute("aria-haspopup", "dialog");
  button.style.setProperty("--gift-color", gift.color);
  const icon = document.createElement("span");
  icon.className = "gift-pack";
  icon.setAttribute("aria-hidden", "true");
  button.append(icon);
  button.addEventListener("click", () => {
    giftLetterTitle.textContent = gift.title;
    giftLetterBody.textContent = gift.message;
    syncGlassControls("");
    giftLetter.showModal();
  });
  giftGroup.append(button);
  const radius = TR_R * Math.pow(1 - gift.height, 1.05);
  return {
    button, x: Math.cos(gift.angle) * radius, z: Math.sin(gift.angle) * radius,
    y: TR_H * gift.height
  };
});

function positionTreeGifts(project) {
  if (giftGroup.hidden) return;
  const reveal = Math.max(0.16, smooth01((treeTime - CFG.t_impact) / 0.75));
  for (const gift of treeGifts) {
    const point = project(gift.x, gift.y, gift.z);
    gift.button.hidden = !point || point[0] < 16 || point[0] > width - 16 || point[1] < 18 || point[1] > height - 64;
    if (gift.button.hidden) continue;
    const [x, y, , depth] = point;
    gift.button.style.opacity = reveal * (0.55 + depth * 0.45);
    const sway = reducedMotion ? 0 : Math.sin(treeTime * 1.3 + gift.y) * 4.5;
    gift.button.style.transform = `translate3d(${Math.round(x) - 22}px, ${Math.round(y) - 9}px, 0) rotate(${sway}deg)`;
  }
}

function makeReferenceGlow(size = 240) {
  const c = document.createElement("canvas"); c.width = size; c.height = size;
  const g = c.getContext("2d"); const half = size / 2;
  for (let i = 48; i > 0; i--) {
    const rad = (half * i) / 48, k = Math.pow((48 - i) / 48, 2.2);
    g.fillStyle = `rgba(${Math.round(168 * k * 0.68)},${Math.round(244 * k * 0.68)},${Math.round(255 * k * 0.68)},${(0.08 + k * 0.24).toFixed(3)})`;
    g.beginPath(); g.arc(half, half, rad, 0, Math.PI * 2); g.fill();
  }
  return c;
}
function createGlowSprite(inner, mid, outer, size = 56) {
  const c = document.createElement("canvas"); c.width = size; c.height = size;
  const g = c.getContext("2d"); const h = size / 2;
  const grad = g.createRadialGradient(h, h, 0, h, h, h);
  grad.addColorStop(0, inner); grad.addColorStop(0.28, mid); grad.addColorStop(0.65, outer); grad.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = grad; g.fillRect(0, 0, size, size);
  return c;
}

const STAR_GLOW = makeReferenceGlow(260);
const SPRITES = {
  deepBlue:  createGlowSprite("#ffffff", "rgba(76, 172, 255, 0.95)", "rgba(20, 92, 220, 0.24)", 56),
  skyBlue:   createGlowSprite("#ffffff", "rgba(132, 222, 255, 0.96)", "rgba(42, 148, 245, 0.24)", 56),
  teal:      createGlowSprite("#ffffff", "rgba(92, 242, 232, 0.96)", "rgba(24, 168, 172, 0.24)", 56),
  emerald:   createGlowSprite("#f2fff8", "rgba(62, 242, 158, 0.95)", "rgba(16, 158, 96, 0.24)", 56),
  mintGreen: createGlowSprite("#ffffff", "rgba(138, 255, 206, 0.96)", "rgba(38, 198, 142, 0.24)", 56),
  iceWhite:  createGlowSprite("#ffffff", "rgba(222, 250, 255, 0.96)", "rgba(128, 215, 248, 0.22)", 52),
  warmGold:  createGlowSprite("#fffdf2", "rgba(255, 218, 134, 0.92)", "rgba(218, 152, 54, 0.18)", 48),
  petalPink: createGlowSprite("#fff5fa", "rgba(255, 132, 177, 0.98)", "rgba(222, 55, 126, 0.25)", 56),
  blush:     createGlowSprite("#fff7fc", "rgba(255, 178, 218, 0.98)", "rgba(240, 96, 178, 0.24)", 56),
  rose:      createGlowSprite("#fff5fb", "rgba(255, 146, 202, 0.98)", "rgba(216, 70, 158, 0.26)", 56),
  lilac:     createGlowSprite("#fff7ff", "rgba(200, 155, 255, 0.98)", "rgba(129, 76, 237, 0.26)", 56)
};

// 常态烟花只用蓝绿色系；粉红模式另用一组粉色烟花。
const ICE_FIREWORK_PALETTES = [
  { sprites: [SPRITES.deepBlue, SPRITES.skyBlue],   rgb: "82,182,255",  innerRgb: "198,242,255" },
  { sprites: [SPRITES.teal, SPRITES.iceWhite],      rgb: "96,246,238",  innerRgb: "220,255,252" },
  { sprites: [SPRITES.emerald, SPRITES.mintGreen],  rgb: "68,242,164",  innerRgb: "190,255,222" },
  { sprites: [SPRITES.skyBlue, SPRITES.teal],       rgb: "110,226,255", innerRgb: "148,255,240" },
  { sprites: [SPRITES.mintGreen, SPRITES.iceWhite], rgb: "142,255,208", innerRgb: "232,255,246" },
  { sprites: [SPRITES.deepBlue, SPRITES.mintGreen], rgb: "96,214,246",  innerRgb: "206,250,255" }
];
const PINK_FIREWORK_PALETTES = [
  { sprites: [SPRITES.petalPink, SPRITES.blush], rgb: "255,146,199", innerRgb: "255,231,246" },
  { sprites: [SPRITES.rose, SPRITES.blush],      rgb: "255,118,188", innerRgb: "255,216,238" },
  { sprites: [SPRITES.blush, SPRITES.petalPink], rgb: "255,178,220", innerRgb: "255,240,250" }
];
function recolorFireworks(pink) {
  const source = pink ? PINK_FIREWORK_PALETTES : ICE_FIREWORK_PALETTES;
  let i = 0;
  for (const p of grandFwParticles) {
    const pal = source[i % source.length];
    p.sprite = (i++ % 2) ? pal.sprites[0] : pal.sprites[1];
    p.rgb = pal.rgb;
  }
  for (const fl of skyGlowFlashes) fl.color = source[0].rgb;
  for (const s of risingSparks) s.sprite = source[0].sprites[0];
  glassStardust.forEach((s, idx) => {
    s.sprite = pink
      ? [SPRITES.petalPink, SPRITES.blush, SPRITES.rose][idx % 3]
      : [SPRITES.iceWhite, SPRITES.skyBlue, SPRITES.teal, SPRITES.mintGreen][idx % 4];
  });
}

function weightedChoice(indices, weights) {
  let r = Math.random();
  for (let i = 0; i < indices.length; i++) { r -= weights[i]; if (r <= 0) return indices[i]; }
  return indices[indices.length - 1];
}

const treePoints = [];
(function buildPoints() {
  const { turns, strands, strand_dots, tiers, fuzz_dots, trunk_orbit_dots, ground_dots, ring_count, t_vortex, vortex_dur } = CFG;
  function add(x, y, z, size, ci, app, dur, kind = 0, spinRate = 0) {
    treePoints.push({ x, y, z, size, ci, app, dur, r0: Math.hypot(x, z), th0: Math.atan2(z, x), kind, spinRate });
  }
  for (let sd = 0; sd < strands; sd++) {
    const ao = (sd * 2 * Math.PI) / strands;
    for (let i = 0; i < strand_dots; i++) {
      const f = i / (strand_dots - 1);
      const base_r = TR_R * Math.pow(1.0 - f, 1.05);
      const r = base_r * (1.0 + 0.14 * Math.sin(f * turns * tiers * 0.9));
      const th = f * turns * 2 * Math.PI + ao;
      const app = t_vortex + f * 0.48 + Math.random() * 0.43;
      const dur = vortex_dur * (0.85 + Math.random() * 0.30);
      add(Math.cos(th) * r, f * TR_H, Math.sin(th) * r, 2.15, weightedChoice([0, 1, 2], [0.42, 0.34, 0.24]), app, dur, 0);
      add(Math.cos(th) * r * 0.9, f * TR_H, Math.sin(th) * r * 0.9, 1.7, weightedChoice([1, 2, 3], [0.4, 0.36, 0.24]), app, dur, 0);
    }
  }
  for (let i = 0; i < fuzz_dots; i++) {
    const f = Math.pow(Math.random(), 0.8);
    const r = TR_R * Math.pow(1.0 - f, 1.05) * (0.55 + Math.random() * 0.47);
    const th = Math.random() * Math.PI * 2;
    add(Math.cos(th) * r, f * TR_H, Math.sin(th) * r, Math.random() < 0.5 ? 1.2 : 1.65,
        weightedChoice([1, 2, 3], [0.4, 0.38, 0.22]), t_vortex + f * 0.43 + Math.random() * 0.46, vortex_dur * (0.85 + Math.random() * 0.35), 0);
  }
  for (let i = 0; i < trunk_orbit_dots; i++) {
    const isCore = i < trunk_orbit_dots * 0.32;
    const f = isCore ? (Math.random() * 0.62) : (Math.random() * 0.94);
    const r = isCore ? (4 + Math.random() * 18 * (1.1 - f * 0.5)) : (18 + Math.random() * (TR_R * 0.48) * (1.15 - f * 0.68));
    const th = Math.random() * Math.PI * 2;
    const ci = isCore ? weightedChoice([5, 6, 0], [0.45, 0.35, 0.2]) : weightedChoice([5, 6, 7, 1, 2], [0.28, 0.24, 0.18, 0.16, 0.14]);
    add(Math.cos(th) * r, f * TR_H, Math.sin(th) * r, isCore ? 1.85 : (Math.random() < 0.5 ? 1.35 : 1.8),
        ci, t_vortex + Math.random() * 0.65, vortex_dur * (0.8 + Math.random() * 0.35), 2,
        (0.35 + Math.random() * 0.85) * (Math.random() < 0.85 ? 1 : -1));
  }
  for (let i = 0; i < ground_dots; i++) {
    const ang = Math.random() * Math.PI * 2;
    const rad = Math.pow(Math.random(), 0.45) * TR_R * 3.6;
    add(Math.cos(ang) * rad, -2, Math.sin(ang) * rad, Math.random() < 0.5 ? 1.2 : 1.6,
        weightedChoice([5, 6, 7, 8, 9], [0.3, 0.3, 0.2, 0.12, 0.08]), 0.12 + (rad / (TR_R * 3.6)) * 0.65, 1.0, 1);
  }
  for (let ring = 0; ring < ring_count; ring++) {
    const rad = TR_R * (0.55 + ring * 0.21);
    const n = Math.floor(110 + ring * 34);
    const app = 0.16 + (rad / (TR_R * 3.6)) * 0.7;
    for (let i = 0; i < n; i++) {
      const ang = (i / n) * Math.PI * 2 + ring * 0.42;
      const rr = rad + (Math.random() - 0.5) * 3.0;
      add(Math.cos(ang) * rr, -2, Math.sin(ang) * rr, Math.random() < 0.5 ? 1.2 : 1.65,
          weightedChoice([5, 6, 7, 8], [0.32, 0.3, 0.24, 0.14]), Math.max(0.05, app + (Math.random() - 0.5) * 0.12), 1.15, 1);
    }
  }
})();

const STAR_DOTS = (function buildStarShape() {
  const outer = 1.0, inner = 0.42, verts = [];
  for (let i = 0; i < 10; i++) {
    const ang = -Math.PI / 2 + (i * Math.PI) / 5;
    const r = i % 2 === 0 ? outer : inner;
    verts.push([Math.cos(ang) * r, -Math.sin(ang) * r]);
  }
  const dense = [];
  for (let i = 0; i < verts.length; i++) {
    const a = verts[i], b = verts[(i + 1) % verts.length];
    for (let k = 0; k < 9; k++) dense.push([a[0] + (b[0] - a[0]) * (k / 9), a[1] + (b[1] - a[1]) * (k / 9)]);
  }
  const filled = [];
  while (filled.length < 260) {
    const rx = (Math.random() * 2 - 1) * 0.95, ry = (Math.random() * 2 - 1) * 0.95;
    let hits = 0;
    for (let j = 0; j < verts.length; j++) {
      const a = verts[j], b = verts[(j + 1) % verts.length];
      if ((a[1] > ry) !== (b[1] > ry) && rx < a[0] + ((ry - a[1]) / (b[1] - a[1] + 1e-9)) * (b[0] - a[0])) hits++;
    }
    if (hits % 2 === 1) filled.push([rx, ry]);
  }
  return dense.concat(filled);
})();

const grandRockets = [], risingSparks = [], grandFwParticles = [], skyGlowFlashes = [];

function launchGrandFirework(targetX, targetY, style = 0, origin = null) {
  const tx = targetX, ty = targetY;
  const palettes = colorTarget === 1 ? PINK_FIREWORK_PALETTES : ICE_FIREWORK_PALETTES;
  const pick = palettes[style % palettes.length];
  const kind = ["chrysanthemum", "willow", "crackle"][Math.floor(Math.random() * 3)];
  const sx = origin ? origin.x : tx + (Math.random() - 0.5) * width * 0.15;
  const bend = (Math.random() - 0.5) * width * 0.13;
  grandRockets.push({
    sx, sy: origin ? origin.y : groundY - 8, tx, ty, bend, elapsed: -(origin?.delay ?? 0),
    duration: (origin ? 0.50 : 0.65) + Math.random() * 0.18, carry: 0,
    palette: pick, kind: origin?.crown ? "crown" : kind
  });
}

function drawRisingFireworkSparks(dt) {
  const sparkScale = Math.max(0.56, Math.min(1.15, Math.min(width, height) / 760));
  for (let i = grandRockets.length - 1; i >= 0; i--) {
    const lift = grandRockets[i];
    const previous = Math.max(0, lift.elapsed);
    lift.elapsed = Math.min(lift.duration, lift.elapsed + dt);
    if (lift.elapsed <= 0) continue;
    lift.carry += (lift.elapsed - previous) * (reducedMotion ? 105 : 285);
    const count = Math.floor(lift.carry);
    lift.carry -= count;
    for (let j = 0; j < count; j++) {
      const progress = (previous + (lift.elapsed - previous) * (j + Math.random()) / count) / lift.duration;
      const x = THREE.MathUtils.lerp(lift.sx, lift.tx, progress) + Math.sin(progress * Math.PI) * lift.bend;
      const y = THREE.MathUtils.lerp(lift.sy, lift.ty, 1 - Math.pow(1 - progress, 1.48));
      risingSparks.push({
        x: x + (Math.random() - 0.5) * 17 * sparkScale,
        y: y + (Math.random() - 0.5) * 14 * sparkScale,
        vx: (Math.random() - 0.5) * 86 * sparkScale,
        vy: (Math.random() * 57 - 97) * sparkScale,
        age: 0, life: 0.13 + Math.random() * 0.27,
        size: (1.4 + Math.random() * 3.8) * sparkScale,
        seed: Math.random() * Math.PI * 2,
        sprite: Math.random() < 0.18
          ? (colorTarget === 1 ? SPRITES.petalPink : SPRITES.iceWhite)
          : lift.palette.sprites[j % lift.palette.sprites.length]
      });
    }
    if (lift.elapsed >= lift.duration) {
      explodeGrandFirework(lift.tx, lift.ty, lift.palette, lift.kind);
      grandRockets.splice(i, 1);
    }
  }

  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  for (let i = risingSparks.length - 1; i >= 0; i--) {
    const spark = risingSparks[i];
    spark.age += dt;
    const fraction = spark.age / spark.life;
    if (fraction >= 1) {
      risingSparks.splice(i, 1);
      continue;
    }
    spark.x += spark.vx * dt;
    spark.vy += 215 * sparkScale * dt;
    spark.y += spark.vy * dt;
    const flicker = 0.52 + 0.48 * Math.sin(spark.seed + spark.age * 61) ** 2;
    const size = spark.size * (1 - fraction * 0.47);
    ctx.globalAlpha = flicker * (1 - fraction) ** 1.15;
    ctx.drawImage(spark.sprite, spark.x - size, spark.y - size, size * 2, size * 2);
  }
  ctx.restore();
}

function explodeGrandFirework(x, y, palette, kind) {
  const isCrown = kind === "crown";
  skyGlowFlashes.push({ x, y, radius: Math.min(width, height) * (0.34 + Math.random() * 0.13), alpha: isCrown ? 0.26 : 0.16, color: palette.rgb });
  const remaining = 1330 - grandFwParticles.length;
  if (remaining < 24) return;

  const isWillow = kind === "willow", isCrackle = isCrown || kind === "crackle";
  const innerTarget = reducedMotion ? 18 : isCrown ? 76 : 46;
  const outerCount = Math.min(Math.floor(remaining * 0.76), reducedMotion ? 32 : isCrown ? 174 : isWillow ? 100 : 120);
  const scaleBoost = Math.max(0.48, Math.min(1.10, Math.min(width, height) / 760));

  for (let i = 0; i < outerCount; i++) {
    const a = (Math.PI * 2 * i) / outerCount + (Math.random() - 0.5) * 0.12;
    const spd = ((isWillow ? 4.4 : isCrown ? 6.5 + 0.8 * Math.sin(a * 7) : 5.3) + Math.random() * 3.8) * scaleBoost;
    grandFwParticles.push({
      x, y, vx: Math.cos(a) * spd, vy: Math.sin(a) * spd,
      drag: isWillow ? 0.968 : 0.973, gravity: isWillow ? 0.056 : 0.042,
      life: 1.0, decay: (isWillow || isCrown ? 0.0068 : 0.0085) + Math.random() * 0.0045,
      size: (isWillow ? 7.5 : 8.5) + Math.random() * 5.0,
      sprite: isWillow ? (colorTarget === 1 ? SPRITES.petalPink : SPRITES.teal) : palette.sprites[i % palette.sprites.length],
      rgb: isWillow ? (colorTarget === 1 ? "255,150,205" : "110,250,238") : palette.rgb,
      crackle: isCrackle && (i % 2 === 0),
      trail: [{ x, y }], maxTrail: isWillow || isCrown ? 9 : 7
    });
  }
  const innerCount = Math.min(innerTarget, remaining - outerCount);
  for (let i = 0; i < innerCount; i++) {
    const a = (Math.PI * 2 * i) / innerCount + Math.random() * 0.14;
    const spd = (2.1 + Math.random() * (isCrown ? 3.2 : 1.9)) * scaleBoost;
    grandFwParticles.push({
      x, y, vx: Math.cos(a) * spd, vy: Math.sin(a) * spd,
      drag: 0.965, gravity: 0.036, life: 1.0, decay: 0.012 + Math.random() * 0.005,
      size: 6.5 + Math.random() * 3.5, sprite: isCrown && i % 3 === 0 ? SPRITES.iceWhite : palette.sprites[1], rgb: palette.innerRgb,
      crackle: isCrown, trail: [{ x, y }], maxTrail: 5
    });
  }
}

function drawGrandFireworksOnOverlay(dt) {
  const step = dt * 60;
  ctx.save(); ctx.globalCompositeOperation = "lighter";
  for (let i = skyGlowFlashes.length - 1; i >= 0; i--) {
    const fl = skyGlowFlashes[i];
    const fg = ctx.createRadialGradient(fl.x, fl.y, 12, fl.x, fl.y, fl.radius);
    fg.addColorStop(0, `rgba(${fl.color}, ${fl.alpha.toFixed(3)})`);
    fg.addColorStop(0.5, `rgba(${fl.color}, ${(fl.alpha * 0.35).toFixed(3)})`);
    fg.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = fg; ctx.beginPath(); ctx.arc(fl.x, fl.y, fl.radius, 0, Math.PI * 2); ctx.fill();
    fl.alpha *= Math.pow(0.935, step); if (fl.alpha < 0.008) skyGlowFlashes.splice(i, 1);
  }
  ctx.restore();

  drawRisingFireworkSparks(dt);

  ctx.save(); ctx.globalCompositeOperation = "lighter";
  for (let i = grandFwParticles.length - 1; i >= 0; i--) {
    const p = grandFwParticles[i];
    p.trail.push({ x: p.x, y: p.y }); if (p.trail.length > p.maxTrail) p.trail.shift();
    const drag = Math.pow(p.drag, step);
    p.vx *= drag; p.vy = p.vy * drag + p.gravity * step;
    p.x += p.vx * step; p.y += p.vy * step; p.life -= p.decay * step;
    if (p.life <= 0) { grandFwParticles.splice(i, 1); continue; }
    const flicker = p.crackle && p.life < 0.42 ? (Math.random() < 0.5 ? 0.25 : 1.35) : 1.0;
    if (p.trail.length > 1) {
      for (let tIdx = 1; tIdx < p.trail.length; tIdx++) {
        const segA = (tIdx / p.trail.length) * p.life * 0.62 * Math.min(1, flicker);
        ctx.strokeStyle = `rgba(${p.rgb}, ${segA.toFixed(3)})`;
        ctx.lineWidth = 1.0 + (tIdx / p.trail.length) * 1.8 * p.life;
        ctx.beginPath(); ctx.moveTo(p.trail[tIdx - 1].x, p.trail[tIdx - 1].y); ctx.lineTo(p.trail[tIdx].x, p.trail[tIdx].y); ctx.stroke();
      }
    }
    const sz = p.size * (width <= 720 ? 0.63 : 0.86) * (0.35 + 0.65 * p.life) * Math.min(1.25, flicker);
    ctx.globalAlpha = Math.min(1, p.life * flicker);
    ctx.drawImage(p.sprite, p.x - sz, p.y - sz, sz * 2, sz * 2);
  }
  ctx.restore();
  ctx.globalAlpha = 1;
}

function drawVortexCrystalTree() {
  const t = treeTime;
  const T_METEOR = CFG.t_meteor, T_IMPACT = CFG.t_impact;
  const rise = reducedMotion ? 1 : smooth01((t - 0.25) / 2.95);
  const pitch = THREE.MathUtils.lerp(-0.47, -0.13, rise) + finalePitchOffset;
  const cy_ = Math.cos(finaleYaw), sy_ = Math.sin(finaleYaw);
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const cam_d = 2.6 * TR_H;
  const target_y = TR_H * THREE.MathUtils.lerp(0.13, 0.43, rise);
  const kz = K * finaleZoom * THREE.MathUtils.lerp(1.13, 1.0, rise);
  const cx = width * THREE.MathUtils.lerp(0.5, width <= 720 ? 0.735 : 0.625, rise);
  const cy = height * THREE.MathUtils.lerp(0.70, 0.515, rise);

  function proj(x, y, z) {
    const x1 = x * cy_ + z * sy_;
    const z1 = -x * sy_ + z * cy_;
    const y2 = y * cp - z1 * sp;
    const z2 = y * sp + z1 * cp;
    const zc = cam_d + z2;
    if (zc < 40) return null;
    const s_ = cam_d / zc;
    let dep = 0.5 - z2 / (2.7 * TR_R);
    if (dep < 0) dep = 0; else if (dep > 1) dep = 1;
    return [cx + x1 * kz * s_, cy - (y2 - target_y) * kz * s_, s_, dep];
  }

  const grounding = proj(0, 0, 0);
  positionTreeGifts(proj);
  drawGlassStardust(grounding);
  BUCKET_LEN.fill(0);
  for (let i = 0; i < treePoints.length; i++) {
    const pt = treePoints[i];
    if (t < pt.app) continue;
    let px3, py3, pz3;
    const u = (t - pt.app) / pt.dur;
    if (u >= 1.0) {
      if (pt.kind === 2) {
        const ang = pt.th0 + t * pt.spinRate;
        const yLoop = ((pt.y + t * 14) % (TR_H * 0.94));
        const rWave = pt.r0 * (0.92 + 0.08 * Math.sin(t * 2.0 + pt.th0));
        px3 = Math.cos(ang) * rWave; py3 = yLoop; pz3 = Math.sin(ang) * rWave;
      } else { px3 = pt.x; py3 = pt.y; pz3 = pt.z; }
    } else {
      const inv = 1.0 - u, ease = 1.0 - inv * inv * inv;
      if (pt.kind === 1) {
        const cr = pt.r0 * (0.12 + 0.88 * ease), ang = pt.th0 - (1.0 - ease) * 2.4;
        px3 = Math.cos(ang) * cr; py3 = -2; pz3 = Math.sin(ang) * cr;
      } else {
        const funnelR = (pt.r0 * 0.22 + 16) * (1.0 - ease) + pt.r0 * ease + Math.sin(u * Math.PI) * 24;
        const ang = pt.th0 - (1.0 - ease) * (7.2 + (pt.y / TR_H) * 5.2);
        const climb = Math.pow(smooth01(u), 1.10);
        px3 = Math.cos(ang) * funnelR; py3 = -2 + (pt.y + 2) * climb; pz3 = Math.sin(ang) * funnelR;
      }
    }
    const p = proj(px3, py3, pz3);
    if (!p) continue;
    if (p[0] < -6 || p[0] > width + 6 || p[1] < -6 || p[1] > height + 6) continue;
    const fadeIn = u < 0.22 ? (u / 0.22) : 1.0;
    const dBin = Math.min(DEPTH_BINS - 1, Math.max(0, Math.floor(p[3] * fadeIn * DEPTH_BINS)));
    // 与引导粒子束同步：光束到达该高度后，再沿环绕与半径方向辐射外扩换色。
    const heightN = Math.max(0, Math.min(1, (py3 + 2) / (TR_H + 2)));
    const pAtH = heightN * 0.82;
    const beamAng = pAtH * 3 * Math.PI * 2;
    const pointAng = Math.atan2(pz3, px3);
    const dAng = Math.abs(((pointAng - beamAng + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI) / Math.PI;
    const beamR = TR_R * Math.pow(Math.max(0, 1 - heightN), 1.05);
    const dRad = Math.min(1, Math.abs(Math.hypot(px3, pz3) - beamR) / (TR_R * 0.9));
    const organic = Math.sin(pt.th0 * 4.3 + px3 * 0.11 + py3 * 0.23) * 0.022;
    const spiralPhase = pAtH + Math.min(1, dAng * 0.6 + dRad * 0.5) * 0.10 + organic;
    const wave = smooth01((colorProgress - spiralPhase) / 0.07);
    const pinkness = colorFrom + (colorTarget - colorFrom) * wave;
    const level = Math.round(pinkness * (COLOR_LEVELS - 1));
    pushBucket(bucketOf(pt.ci, dBin, level), p[0], p[1], Math.max(0.65, pt.size * Math.min(1.0, K) * p[2] * (0.72 + 0.45 * p[3])));
  }

  tctx.clearRect(0, 0, width, height);
  for (let b = 0; b < BUCKET_COUNT; b++) {
    const len = BUCKET_LEN[b];
    if (len === 0) continue;
    tctx.fillStyle = BUCKET_STYLES[b];
    const arr = BUCKETS[b];
    for (let k = 0; k < len; k += 3) tctx.fillRect(arr[k], arr[k + 1], arr[k + 2], arr[k + 2]);
  }

  const tipProj = proj(0, TR_H + 24, 0);
  const tip_sx = tipProj ? tipProj[0] : cx;
  const tip_sy = tipProj ? tipProj[1] : cy - (TR_H * 0.57) * kz;
  const tip_s = tipProj ? tipProj[2] : 1.0;

  let meteorHeadX = tip_sx, meteorHeadY = tip_sy;
  if (t > T_METEOR && t < T_IMPACT) {
    const prog = (t - T_METEOR) / (T_IMPACT - T_METEOR), e = Math.pow(prog, 1.35);
    const sx0 = cx - 0.56 * width, sy0 = tip_sy - 0.14 * height;
    for (let j = 0; j < 48; j++) {
      const ep = Math.max(0.0, e - j * 0.011);
      const mx = sx0 + (tip_sx - sx0) * ep, my = sy0 + (tip_sy - sy0) * ep;
      const k = 1.0 - j / 48.0, d = Math.max(1, 4.4 * k * (0.6 + 0.4 * prog));
      tctx.fillStyle = `rgb(${Math.round(196 * k + 40 * k)},${Math.round(246 * k)},${Math.round(255 * k)})`;
      tctx.fillRect(mx, my, d, d);
    }
    meteorHeadX = sx0 + (tip_sx - sx0) * e; meteorHeadY = sy0 + (tip_sy - sy0) * e;
    tctx.fillStyle = "rgb(245, 255, 255)";
    tctx.fillRect(meteorHeadX - 3, meteorHeadY - 3, 6.5, 6.5);
  }

  if (t >= T_IMPACT && t < T_IMPACT + 1.35) {
    const k = (t - T_IMPACT) / 1.35, rr = 38.0 + k * TR_R * 5.5, fade = Math.pow(1.0 - k, 1.8);
    tctx.fillStyle = `rgb(${Math.round(195 * fade)},${Math.round(250 * fade)},${Math.round(255 * fade)})`;
    for (let i = 0; i < 200; i++) {
      const a2 = (i / 200) * Math.PI * 2;
      const p = proj(Math.cos(a2) * rr, -2, Math.sin(a2) * rr);
      if (!p) continue;
      const d = Math.max(1.2, (2.8 - 1.4 * k) * p[2]);
      tctx.fillRect(p[0], p[1], d, d);
    }
  }

  if (t >= T_IMPACT) {
    const prog = Math.min(1.0, (t - T_IMPACT) / 0.45), e = 1.0 - Math.pow(1.0 - prog, 3);
    const tw = 29.0 * Math.min(1, K + 0.2) * tip_s * (0.65 + 0.35 * e) * (1.0 + 0.05 * Math.sin(t * 1.8));
    tctx.fillStyle = lightsEnabled ? "#fff8de" : "#a8cad5";
    for (let i = 0; i < STAR_DOTS.length; i++) tctx.fillRect(tip_sx + STAR_DOTS[i][0] * tw, tip_sy - STAR_DOTS[i][1] * tw, 2.0, 2.0);
  }

  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  ctx.drawImage(treeLayer, 0, 0, width, height);

  const bw = bloomCanvas.width, bh = bloomCanvas.height;
  bctx.clearRect(0, 0, bw, bh);
  bctx.imageSmoothingEnabled = true; bctx.imageSmoothingQuality = "high";
  bctx.drawImage(treeLayer, 0, 0, bw, bh);

  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
  ctx.globalAlpha = lightsEnabled ? 0.78 : 0.26; ctx.drawImage(bloomCanvas, 0, 0, width, height);


  if (t > T_METEOR && t < T_IMPACT) {
    const gSz = 110 * tip_s;
    ctx.globalAlpha = 0.72; ctx.drawImage(STAR_GLOW, meteorHeadX - gSz / 2, meteorHeadY - gSz / 2, gSz, gSz);
  } else if (t >= T_IMPACT) {
    const pulse = 1.0 + 0.06 * Math.sin(t * 2.2), gSz = 175 * Math.min(1, K + 0.2) * tip_s * pulse;
    ctx.globalAlpha = lightsEnabled ? 0.76 : 0.15; ctx.drawImage(STAR_GLOW, tip_sx - gSz / 2, tip_sy - gSz / 2, gSz, gSz);
  }
  ctx.restore();

  drawColorWave(proj);

  if (t >= T_IMPACT && t < T_IMPACT + 0.36) {
    const k = Math.max(0.0, 1.0 - (t - T_IMPACT) / 0.36);
    ctx.fillStyle = `rgba(240, 252, 255, ${((reducedMotion ? 0.015 : 0.055) * Math.pow(k, 2.4)).toFixed(3)})`;
    ctx.fillRect(0, 0, width, height);
  }
}

function releaseGlassShard(shard) {
  glScene.remove(shard.mesh);
  shard.mesh.geometry.dispose();
  shard.mesh.material.dispose();
}

function updateScene(dt) {
  starFieldMat.uniforms.uTime.value = time;
  auroraMat.uniforms.uTime.value = time;
  auroraMat.uniforms.uPink.value = colorT;

  // 默认极其缓慢优雅的自动旋转（拖拽时自动让权）
  if (!finaleActive && globeAutoRotate && !isDragging) orbit.targetTheta += dt * CFG.globe_spin;
  if (finaleActive && !reducedMotion) {
    const glide = smooth01(treeTime / 2.9);
    const dip = smooth01(treeTime / 0.65) * (1 - glide);
    orbit.targetPhi = finaleOpeningPhi + dip * 0.20;
    orbit.targetLookAtY = DEFAULT_ORBIT.lookAtY + 1.05 * glide;
  }

  const damp = 1 - Math.exp(-dt * 7.0);
  orbit.theta += (orbit.targetTheta - orbit.theta) * damp;
  orbit.phi += (orbit.targetPhi - orbit.phi) * damp;
  orbit.radius += (orbit.targetRadius - orbit.radius) * damp;
  orbit.lookAt.y += (orbit.targetLookAtY - orbit.lookAt.y) * damp;

  glCamera.position.set(
    orbit.lookAt.x + orbit.radius * Math.sin(orbit.phi) * Math.sin(orbit.theta),
    orbit.lookAt.y + orbit.radius * Math.cos(orbit.phi),
    orbit.lookAt.z + orbit.radius * Math.sin(orbit.phi) * Math.cos(orbit.theta)
  );
  glCamera.lookAt(orbit.lookAt);

  // 球外雪花控制（独立景深运动）
  outerSnowPoints.visible = snowEnabled;
  if (snowEnabled) {
    const outArr = outerSnowGeo.attributes.position.array;
    for (let i = 0; i < outerSnowCount; i++) {
      const v = outerSnowVel[i];
      let y = outArr[i * 3 + 1] - v.vy * dt;
      let x = outArr[i * 3] + Math.sin(time * v.freq + v.ph) * v.amp * dt;
      if (y < -2.6) y = 12.8;
      outArr[i * 3] = x; outArr[i * 3 + 1] = y;
    }
    outerSnowGeo.attributes.position.needsUpdate = true;
  }

  // 球内动画（彩灯闪烁、木屋暖光、烟囱细烟、球内雪花）
  if (globeRoot.visible) {
    clickGlowPulse *= Math.pow(0.24, dt);
    snowSwirlBoost *= Math.pow(0.42, dt);

    innerWallMat.uniforms.uPulse.value = clickGlowPulse;
    innerWallMat.uniforms.uTime.value = time;
    outerGlassShaderMat.uniforms.uPulse.value = clickGlowPulse;
    outerGlassShaderMat.uniforms.uTime.value = time;
    if (snowSparkleMat) snowSparkleMat.uniforms.uTime.value = time;
    if (causticsMat) causticsMat.uniforms.uTime.value = time;
    clickPulseLight.intensity = clickGlowPulse * 4.0;

    // 圣诞树灯光、小屋暖光与双复古路灯统一开关和呼吸闪烁
    const lm = lightsEnabled ? 1.0 : 0.0;
    for (let i = 0; i < treeFairyBulbs.length; i++) {
      const b = treeFairyBulbs[i];
      b.mat.emissiveIntensity = lm * (0.55 + 1.50 * (0.5 + 0.5 * Math.sin(time * b.speed + b.phase)) + clickGlowPulse * 1.3);
    }
    for (let i = 0; i < treeLightHalos.length; i++) {
      const h = treeLightHalos[i];
      h.mat.opacity = lm * (0.24 + 0.30 * (0.5 + 0.5 * Math.sin(time * h.speed + h.phase)) + clickGlowPulse * 0.22);
    }
    if (fairyWireMat) fairyWireMat.emissiveIntensity = lm * 0.78;
    if (treeStarMesh) {
      treeStarMesh.rotation.y = 0.10;
      treeStarMesh.material.emissiveIntensity = lm * (1.65 + 0.40 * Math.sin(time * 2.8) + clickGlowPulse * 1.2);
    }
    if (treeStarHalo) treeStarHalo.material.opacity = lm * (0.72 + 0.14 * Math.sin(time * 2.8));
    if (treePointLight) treePointLight.intensity = lm * (1.40 + 0.22 * Math.sin(time * 2.5) + clickGlowPulse * 1.1);

    const hearth = 1.83 + 0.10 * Math.sin(time * 2.4) + 0.04 * Math.sin(time * 6.3) + clickGlowPulse * 0.85;
    cottageWindowMats.forEach(m => { m.emissiveIntensity = hearth; });
    cottageLights.forEach(l => { l.intensity = 1.85 + 0.12 * Math.sin(time * 2.2); });

    lampItems.forEach(item => {
      const flick = 0.94 + 0.06 * Math.sin(time * 3.4 + item.phase);
      item.bulbMat.emissiveIntensity = 2.10 * flick;
      item.halo.material.opacity = 0.60 * flick;
      item.light.intensity = 1.20 * flick;
    });

    // 村中小鹿轻微自然抬头微动
    if (miniDeerGroup && miniDeerGroup.userData.headUnit) {
      miniDeerGroup.userData.headUnit.rotation.z = Math.sin(time * 1.35) * 0.06;
      miniDeerGroup.userData.headUnit.rotation.y = Math.sin(time * 0.75) * 0.14;
    }

    // 烟囱柔和烟雾粒子上升
    const sPos = smokeGeo.attributes.position.array;
    const sAlp = smokeGeo.attributes.aAlpha.array;
    for (let i = 0; i < smokeCount; i++) {
      const sd = smokeData[i];
      sd.age = (sd.age + dt * 0.24) % 1.0;
      const a = sd.age;
      sPos[i * 3]     = chimneyOriginLocal.x + Math.sin(time * 1.1 + sd.seed + a * 4.0) * (0.04 + a * 0.14);
      sPos[i * 3 + 1] = chimneyOriginLocal.y + a * 0.96;
      sPos[i * 3 + 2] = chimneyOriginLocal.z + Math.cos(time * 0.9 + sd.seed + a * 3.2) * (0.04 + a * 0.12);
      sAlp[i] = Math.sin(a * Math.PI) * 0.65;
    }
    smokeGeo.attributes.position.needsUpdate = true;
    smokeGeo.attributes.aAlpha.needsUpdate = true;

    // 球内雪花独立轻柔飘落（严格不穿透球壳）
    innerSnowPoints.visible = snowEnabled;
    if (snowEnabled) {
      const inArr = innerSnowGeo.attributes.position.array;
      const swirlMul = 1.0 + snowSwirlBoost * 7.8;
      for (let i = 0; i < innerSnowCount; i++) {
        const s = innerSnowData[i];
        s.a += s.swirl * swirlMul * dt;
        s.y -= s.vy * (1.0 - Math.min(0.55, snowSwirlBoost * 0.4)) * dt;
        if (snowSwirlBoost > 0.22) s.y += Math.sin(s.a * 2.0 + s.ph) * snowSwirlBoost * 0.55 * dt;
        if (s.y < -1.52) s.y = 2.02;
        if (s.y > 2.06) s.y = -0.92;
        const maxR = Math.sqrt(Math.max(0.04, Math.pow(GLOBE_R * 0.89, 2) - s.y * s.y));
        const r = Math.min(maxR * 0.96, s.radFrac * maxR);
        inArr[i * 3]     = Math.cos(s.a) * r + Math.sin(time * 1.2 + s.ph) * 0.03;
        inArr[i * 3 + 1] = s.y;
        inArr[i * 3 + 2] = Math.sin(s.a) * r + Math.cos(time * 1.1 + s.ph) * 0.03;
        const snowFloor = getInteriorSnowY(inArr[i * 3], inArr[i * 3 + 2]);
        innerSnowFade[i] = THREE.MathUtils.smoothstep(s.y - snowFloor, 0, 0.25)
          * (1 - THREE.MathUtils.smoothstep(s.y, 1.77, 2.02));
      }
      innerSnowGeo.attributes.position.needsUpdate = true;
      innerSnowGeo.attributes.aFade.needsUpdate = true;
    }

  }

  // 3D 玻璃碎片物理下落
  for (let i = shards3D.length - 1; i >= 0; i--) {
    const s = shards3D[i];
    s.vy -= 9.8 * dt;
    s.mesh.position.x += s.vx * dt; s.mesh.position.y += s.vy * dt; s.mesh.position.z += s.vz * dt;
    s.mesh.rotation.x += s.rx * dt; s.mesh.rotation.y += s.ry * dt;
    s.life -= s.decay * dt;
    s.mesh.material.opacity = Math.max(0, s.life * 0.85);
    if (s.life <= 0) {
      releaseGlassShard(s);
      shards3D.splice(i, 1);
    }
  }

}

window.addEventListener("resize", updateLayout);
updateLayout();
playStageTrack(openingTrack);

function animate(nowTs) {
  const dt = Math.min((nowTs - lastFrameTs) / 1000, 0.05);
  lastFrameTs = nowTs;
  time += dt;

  updateFinaleFade();
  updateColorTransition(dt);
  updateScene(dt);
  updateGlassExperience(dt);
  renderCrystal();
  if (finaleActive) drawStarfieldFinale(dt);
  sampleGestureCamera(nowTs);
  requestAnimationFrame(animate);
}
requestAnimationFrame(animate);

let activePointers = new Map();
let lastPinchDist = 0;
let startPX = 0, startPY = 0;

glCanvas.addEventListener("pointerdown", (e) => {
  if (e.button !== 0) return;
  glCanvas.setPointerCapture(e.pointerId);
  activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (activePointers.size === 1) {
    isDragging = true; dragMoved = false;
    startPX = lastPX = e.clientX;
    startPY = lastPY = e.clientY;
  } else if (activePointers.size === 2) {
    const pts = Array.from(activePointers.values());
    lastPinchDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
    dragMoved = true;
  }
});

window.addEventListener("pointermove", (e) => {
  if (!activePointers.has(e.pointerId)) return;
  activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (activePointers.size === 2) {
    const pts = Array.from(activePointers.values());
    const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
    const delta = dist - lastPinchDist;
    lastPinchDist = dist;
    if (finaleActive) finaleZoom = THREE.MathUtils.clamp(finaleZoom + delta * 0.003, 0.68, 1.45);
    else orbit.targetRadius = Math.max(4.8, Math.min(DEFAULT_ORBIT.radius * 1.48, orbit.targetRadius - delta * 0.025));
    return;
  }
  if (!isDragging) return;
  const dx = e.clientX - lastPX, dy = e.clientY - lastPY;
  if (Math.hypot(e.clientX - startPX, e.clientY - startPY) > 7) dragMoved = true;

  if (finaleActive) {
    finaleYaw -= dx * 0.0065;
    finalePitchOffset = THREE.MathUtils.clamp(finalePitchOffset + dy * 0.0035, -0.3, 0.32);
  } else {
    orbit.targetTheta -= dx * 0.0072;
    orbit.targetPhi = Math.max(0.55, Math.min(1.62, orbit.targetPhi - dy * 0.0052));
  }
  lastPX = e.clientX; lastPY = e.clientY;
});

window.addEventListener("pointerup", (e) => {
  const cleanTap = activePointers.size === 1 && activePointers.has(e.pointerId) && !dragMoved;
  activePointers.delete(e.pointerId);
  if (cleanTap && e.target === glCanvas) touchGlass(e.clientX, e.clientY);
  updatePointerAfterRelease();
});
window.addEventListener("pointercancel", (e) => {
  activePointers.delete(e.pointerId);
  updatePointerAfterRelease();
});

function updatePointerAfterRelease() {
  isDragging = activePointers.size !== 0;
  if (activePointers.size === 1) {
    const [point] = activePointers.values();
    lastPX = point.x;
    lastPY = point.y;
  }
}

glCanvas.addEventListener("wheel", (e) => {
  const delta = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? height : 1);
  if (finaleActive) finaleZoom = THREE.MathUtils.clamp(finaleZoom * Math.exp(-delta * 0.001), 0.68, 1.45);
  else orbit.targetRadius = Math.max(4.8, Math.min(DEFAULT_ORBIT.radius * 1.48, orbit.targetRadius * Math.exp(delta * 0.001)));
}, { passive: true });

btnAutoRotate.addEventListener("click", () => {
  globeAutoRotate = !globeAutoRotate;
  syncAutoRotateBtn();
});

btnResetView.addEventListener("click", resetView);

btnSnow.addEventListener("click", () => {
  snowEnabled = !snowEnabled;
  syncSnowButton();
});

function syncSnowButton() {
  btnSnow.textContent = snowEnabled ? "雪花: 开" : "雪花: 关";
  btnSnow.classList.toggle("active", snowEnabled);
  btnSnow.setAttribute("aria-pressed", String(snowEnabled));
}
syncSnowButton();

btnLights.addEventListener("click", () => {
  lightsEnabled = !lightsEnabled;
  btnLights.textContent = lightsEnabled ? "灯光: 开" : "灯光: 关";
  btnLights.classList.toggle("active", lightsEnabled);
  btnLights.setAttribute("aria-pressed", String(lightsEnabled));
});

btnColorIce.addEventListener("click", () => setTreeColor("ice"));
btnColorPink.addEventListener("click", () => setTreeColor(colorTarget === 1 ? "ice" : "pink"));

btnBreak.addEventListener("click", () => touchGlass());
btnReplay.addEventListener("click", resetGlassExperience);
}); // end startApp
</script>
</body>
</html>
"""


def _resolve_audio_path(name: str) -> Path:
    path = Path(name).expanduser()
    if not path.is_absolute():
        path = Path(__file__).resolve().parent / path
    return path


def _embed_audio(config: dict, file_key: str, label: str) -> tuple:
    """把音乐文件内嵌为 data URI；文件缺失时返回空 URI，页面会提示上传。"""
    name = config.get(file_key)
    if not name:
        print(f"提示：未配置{label}文件，请使用命令行参数指定音乐文件。")
        return "", True
    path = _resolve_audio_path(name)
    if not path.is_file():
        print(f"提示：找不到{label}文件 {path}，请使用命令行参数指定有效的音乐文件。")
        return "", True
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return "data:audio/mpeg;base64," + data, False


def generate_html(config: dict) -> Path:
    three_path = Path(__file__).with_name("three.r147.min.js")
    three_script = ""
    if three_path.is_file():
        library = three_path.read_text(encoding="utf-8").replace("</script", "<\\/script")
        three_script = "<script>\n" + library + "\n</script>"
    finale_uri, _ = _embed_audio(config, "finale_audio_file", "终曲")
    opening_uri, _ = _embed_audio(config, "opening_audio_file", "开场音乐")
    local_hand_runtime = Path(__file__).with_name("hand-fireworks-runtime.js").is_file()
    html = (
        HTML_TEMPLATE
        .replace("__THREE_SCRIPT__", three_script)
        .replace("__FINALE_AUDIO_URI__", finale_uri)
        .replace("__OPENING_AUDIO_URI__", opening_uri)
        .replace("__HAS_LOCAL_HAND_RUNTIME__", json.dumps(local_hand_runtime))
        .replace("__PAGE_TITLE__", config["page_title"])
        .replace("__CONFIG_JSON__", json.dumps(config, ensure_ascii=False))
    )
    output_path = (Path(__file__).resolve().parent / config["output_file"]).resolve()
    output_path.write_text(html, encoding="utf-8")
    return output_path


def config_from_args(argv=None) -> dict:
    parser = argparse.ArgumentParser(
        description="生成 CRYSTAL CHRISTMAS 页面；音乐文件和开始时间都可由使用者指定。"
    )
    parser.add_argument("--opening-audio", dest="opening_audio_file",
                        help="水晶球观赏阶段音乐文件（mp3 等浏览器支持的格式）")
    parser.add_argument("--opening-start", type=float, dest="opening_source_start",
                        help="开场音乐从文件的第几秒开始播放")
    parser.add_argument("--finale-audio", dest="finale_audio_file",
                        help="打碎水晶球后终曲的音乐文件")
    parser.add_argument("--finale-start", type=float, dest="finale_source_start",
                        help="终曲从文件的第几秒开始播放")
    parser.add_argument("--output", dest="output_file", help="输出 HTML 文件名")
    parser.add_argument("--title", dest="page_title", help="页面标题")
    parser.add_argument("--no-open", action="store_true", help="生成后不自动打开浏览器")
    args = parser.parse_args(argv)
    config = dict(CONFIG)
    for key, value in vars(args).items():
        if value is None or value is False:
            continue
        if key == "no_open":
            config["auto_open_browser"] = False
        else:
            config[key] = value
    return config


if __name__ == "__main__":
    config = config_from_args()
    path = generate_html(config)
    print(f"已生成 CRYSTAL CHRISTMAS 3D 水晶球页面: {path}")
    if config.get("auto_open_browser"):
        webbrowser.open(path.as_uri())
