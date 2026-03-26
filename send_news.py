#!/usr/bin/env python3
"""
Morning News Digest - 자동 뉴스 검색 & Gmail 발송 스크립트
매일 아침 8시에 cron으로 실행하도록 설정하세요.

사용법:
  python send_news.py                    # 기본 키워드로 실행
  python send_news.py AI 반도체 스타트업  # 직접 키워드 지정

설정 방법은 SETUP.md를 참고하세요.
"""

import os
import sys
import smtplib
import json
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import anthropic

# ────────────────────────────────────────────
# ✏️  여기에 본인 설정을 입력하세요
# ────────────────────────────────────────────
GMAIL_ADDRESS   = os.environ.get("GMAIL_ADDRESS", "your_email@gmail.com")   # 발신 Gmail 주소
GMAIL_APP_PW    = os.environ.get("GMAIL_APP_PW", "xxxx xxxx xxxx xxxx")     # Gmail 앱 비밀번호
TO_ADDRESS      = os.environ.get("TO_ADDRESS", "recipient@example.com")      # 수신 이메일
ANTHROPIC_KEY   = os.environ.get("ANTHROPIC_API_KEY", "")                    # Anthropic API 키

DEFAULT_KEYWORDS = ["한국학중앙연구원", "한국고전번역원", "국사편찬위원회"]
# ────────────────────────────────────────────


def search_news_with_claude(keywords: list[str]) -> str:
    """Claude API를 사용해 키워드별 뉴스를 검색하고 요약을 반환한다."""
    client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

    today = datetime.now().strftime("%Y년 %m월 %d일")
    keywords_str = ", ".join(keywords)

    prompt = f"""오늘({today}) 기준으로 최근 36시간(1.5일) 이내에 보도된 뉴스만 검색해주세요.
36시간을 넘은 기사는 제외하고, 반드시 최신 기사만 포함해주세요.
다음 키워드들에 대한 뉴스를 각각 최대 3개씩 검색해주세요.

키워드: {keywords_str}

뉴스 출처는 다음 매체를 우선으로 검색해주세요:
- 한겨레 (hani.co.kr)
- 경향신문 (khan.co.kr)
- 연합뉴스 (yna.co.kr)
- 조선일보 (chosun.com)
- 중앙일보 (joongang.co.kr)
(네이버, 다음 같은 포털 집계 기사는 제외)

각 키워드별로 아래 형식으로 정리해주세요:
- 기사 제목
- 2~3문장 요약 (핵심 내용, 주요 수치/인물 포함)
- 원문 링크

이메일 본문에 바로 사용할 수 있게 깔끔하게 HTML 형식으로 작성해주세요.
저작권을 위해 기사 원문을 그대로 복사하지 말고 반드시 요약해주세요."""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=3000,
        tools=[{"type": "web_search_20250305", "name": "web_search"}],
        messages=[{"role": "user", "content": prompt}]
    )

    # 텍스트 블록만 추출
    result = ""
    for block in response.content:
        if block.type == "text":
            result += block.text

    return result


def build_email_html(news_content: str, keywords: list[str]) -> tuple[str, str]:
    """이메일 제목과 HTML 본문을 생성한다."""
    today = datetime.now().strftime("%Y년 %m월 %d일 (%a)")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    keywords_str = " · ".join(f"#{k}" for k in keywords)

    subject = f"📰 {today} 뉴스 다이제스트 | {' '.join(keywords)}"

    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: 'Apple SD Gothic Neo', Arial, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }}
    .container {{ max-width: 680px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
    .header {{ background: linear-gradient(135deg, #1a73e8, #0d47a1); color: white; padding: 28px 32px; }}
    .header h1 {{ margin: 0; font-size: 22px; }}
    .header p {{ margin: 6px 0 0; opacity: 0.85; font-size: 14px; }}
    .keywords {{ padding: 14px 32px; background: #e8f0fe; font-size: 13px; color: #1a73e8; font-weight: bold; }}
    .content {{ padding: 24px 32px; color: #333; line-height: 1.7; font-size: 15px; }}
    .footer {{ padding: 16px 32px; background: #f8f8f8; font-size: 12px; color: #999; border-top: 1px solid #eee; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>📰 오늘의 뉴스 다이제스트</h1>
      <p>{today}</p>
    </div>
    <div class="keywords">🔍 검색 키워드: {keywords_str}</div>
    <div class="content">
      {news_content}
    </div>
    <div class="footer">
      📌 발송 시각: {now_str} · Morning News Digest 스킬이 자동 발송한 메일입니다.
    </div>
  </div>
</body>
</html>"""

    return subject, html


def send_gmail(subject: str, html_body: str):
    """Gmail SMTP로 이메일을 발송한다."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = GMAIL_ADDRESS
    msg["To"]      = TO_ADDRESS

    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_ADDRESS, GMAIL_APP_PW)
        server.sendmail(GMAIL_ADDRESS, TO_ADDRESS, msg.as_string())

    print(f"✅ 이메일 발송 완료 → {TO_ADDRESS}")


def main():
    keywords = sys.argv[1:] if len(sys.argv) > 1 else DEFAULT_KEYWORDS
    print(f"🔍 뉴스 검색 중... 키워드: {keywords}")

    news_content = search_news_with_claude(keywords)
    subject, html = build_email_html(news_content, keywords)

    print(f"📧 이메일 발송 중...")
    send_gmail(subject, html)


if __name__ == "__main__":
    main()