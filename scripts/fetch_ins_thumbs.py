#!/usr/bin/env python3
"""오늘의 인사이트 허브 · 상단 인사이트 카드 썸네일 가져오기

- 각 카드의 원문 페이지 대표 이미지(og:image · 유튜브 썸네일)를 내려받아
  16:9(800×450) WebP로 잘라 `assets/thumbs/ins-<id>.webp`에 저장한다.
- 외부 이미지가 너무 작거나 내용을 담지 못하는 카드(일러스트레이터 로고,
  제미나이 딥리서치 로고)는 이 스크립트에서 빼고 `gen_thumbs.py`에서 그린다.
- 실행: python3 scripts/fetch_ins_thumbs.py   (리포 루트 기준)
"""
import io
import os
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'thumbs')
W, H = 800, 450
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'

# 카드 id → (저장 파일 이름, 대표 이미지 URL, 원문 URL, 세로 초점 0~1)
SOURCES = {
    'gemini-notebook-2026-12-09': (
        'ins-gemini-notebook.webp',
        'https://storage.googleapis.com/gweb-uniblog-publish-prod/images/01_Hero_Agentic_RAG_Four_Stage_Trace_2784x156.width-1300.png',
        'https://blog.google/innovation-and-ai/products/gemini-notebook/better-quality-structured-notes/'),
    'gemini-flow-nb3-2026-12-08': (
        'ins-gemini-flow.webp',
        'https://storage.googleapis.com/gweb-uniblog-publish-prod/images/NB3Flow_Thumbnail.width-1300.png',
        'https://blog.google/innovation-and-ai/models-and-research/google-labs/google-flow-nano-banana-3/'),
    'nanobanana3-2026-12-09': (
        'ins-nanobanana3.webp',
        'https://pbs.twimg.com/media/HZF1ELFXMAAlEir?format=webp&name=large',
        'https://x.com/noahelhadedy/status/2130612865870495795'),
    'gestalt-2026-12-04': (
        'ins-gestalt.webp',
        'https://www.ai-design.kr/Image/article_gestalt_design_model_01.webp',
        'https://www.ai-design.kr/articles/article-gestalt-design-model.html'),
    'designmd-2026-12-09': (
        'ins-designmd.webp',
        'https://i.ytimg.com/vi/SKfvNDLhjNA/maxresdefault.jpg',
        'https://www.youtube.com/watch?v=SKfvNDLhjNA'),
    'insomnia-2026-12-05': (
        'ins-insomnia.webp',
        'https://cdn.mos.cms.futurecdn.net/e6GLt5Jj8ZYAUgYKwjsBAC-1920-80.jpg',
        'https://www.creativebloq.com/news/this-brand-really-takes-the-cookie-with-its-ph'),
    'visa-2026-12-01': (
        'ins-visa.webp',
        'https://designcompass.org/wp-content/uploads/2026/12/Visa-BaseNYC-Final-2-web-thumbnail.jpg',
        'https://designcompass.org/2026/12/01/visa-brand-identity-refresh-base-design/'),
    'yozm-oliveyoung-cto-2026-12-10': (
        'ins-yozm-oliveyoung.webp',
        'https://yozm.wishket.com/media/news/4086/img-01.jpg',
        'https://yozm.wishket.com/magazine/detail/4086/'),
    'carit-consumer-data-2026': (
        'ins-careet-consumer-data.webp',
        'https://cdn.careet.net/FileData/Picture/202612/d7bdb8a4-ab00-44f7-b760-902287501406_770x426.png',
        'https://www.careet.net/2054'),
    'careet-vibe-coding-brands-2026-12-07': (
        'ins-careet-vibe-coding.webp',
        'https://cdn.careet.net/FileData/Picture/202612/83ceede9-0350-47d5-99d5-557dce09c085_770x426.png',
        'https://www.careet.net/2052'),
    'somako-2026-12-01': (
        'ins-somako.webp',
        'https://d2a8g4hls2bqsk.cloudfront.net/images/2026/12/fe6d963a-ee08-4b63-8deb-af89b9f4135b.jpg',
        'https://letter.wepick.kr/post/26890'),
    'quote-2026-12-04': (
        'ins-quote.webp',
        'https://lenselounge.com/p_ontimetimes_com/post_6420261205043433.webp',
        'https://ontimetimes.com/14466'),
    'hurt-metrics-2026-11-26': (
        'ins-hurt-metrics.webp',
        'https://layl.space/opengraph-image?77c1e384ac18fbb0',
        'https://layl.space/blog/20261126-selling-work-five-metrics'),
    'rate-2026-11-30': (
        'ins-rate.webp',
        'https://cyannest.com/images/og-image.png',
        'https://cyannest.com/community/2027%EB%85%84-%EB%8B%A8%EA%B0%80-%EC%9D%B8%EC%83%81'),
    'productized-2026-11-20': (
        'ins-productized.webp',
        'https://pantheontable.com/brand/og-ko.png?v=d3',
        'https://pantheontable.com/blog/productized-service-freelance-to-business?lang=ko'),
    'johnkoba-2026-12-04': (
        'ins-johnkoba.webp',
        'https://i.ytimg.com/vi/80ZRQViPSUQ/maxresdefault.jpg',
        'https://www.youtube.com/watch?v=80ZRQViPSUQ'),
}


def crop_16x9(im, focus=0.5):
    im = im.convert('RGB')
    w, h = im.size
    if w / h > W / H:                      # 가로가 넓으면 좌우를 자른다
        nw = int(round(h * W / H))
        x = (w - nw) // 2
        return im.crop((x, 0, x + nw, h))
    nh = int(round(w * H / W))             # 세로가 길면 위아래를 자른다
    y = int(round((h - nh) * focus))
    return im.crop((0, y, w, y + nh))


def fetch(url, referer):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Referer': referer})
    return urllib.request.urlopen(req, timeout=30).read()


def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for card_id, (name, url, referer) in SOURCES.items():
        data = fetch(url, referer)
        im = Image.open(io.BytesIO(data))
        im = crop_16x9(im).resize((W, H), Image.LANCZOS)
        path = os.path.join(OUT, name)
        im.save(path, 'WEBP', quality=82, method=6)
        total += os.path.getsize(path)
        print('%-30s %-28s %6.1f KB' % (card_id, name, os.path.getsize(path) / 1024))
    print('fetched %d thumbs, %.1f KB total' % (len(SOURCES), total / 1024))


if __name__ == '__main__':
    main()
