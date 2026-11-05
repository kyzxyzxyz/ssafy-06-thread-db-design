"""심화 과제(F625, F626)용 외부 API 연동 모듈.

- OPENAI_API_KEY 가 설정되지 않았거나 호출에 실패하면 None 을 반환하고,
  도서/쓰레드 저장 자체는 정상적으로 진행되도록 한다.
- OPENAI_BASE_URL 환경변수를 지정하면 (예: SSAFY 제공 프록시) openai 라이브러리가 자동으로 사용한다.
"""

import base64
import json
import logging
from urllib.parse import quote

import requests
from django.conf import settings
from django.core.files.base import ContentFile

logger = logging.getLogger(__name__)

TEXT_MODEL = 'gpt-5-nano'
IMAGE_MODEL = 'dall-e-3'
WIKI_HEADERS = {'User-Agent': 'mypjt-book-community/1.0 (educational project)'}


def _client():
    if not settings.OPENAI_API_KEY:
        return None
    try:
        from openai import OpenAI
    except ImportError:
        logger.warning('openai 라이브러리가 설치되어 있지 않습니다.')
        return None
    return OpenAI(api_key=settings.OPENAI_API_KEY, timeout=60)


def search_wikipedia(name):
    """위키피디아 REST API로 작가 요약 정보와 프로필 사진 URL을 검색한다."""
    for lang in ('ko', 'en'):
        url = f'https://{lang}.wikipedia.org/api/rest_v1/page/summary/{quote(name)}'
        try:
            res = requests.get(url, headers=WIKI_HEADERS, timeout=5)
        except requests.RequestException:
            continue
        if res.status_code != 200:
            continue
        data = res.json()
        if data.get('type') == 'disambiguation':
            continue
        return {
            'extract': data.get('extract', ''),
            'image_url': (data.get('thumbnail') or {}).get('source', ''),
        }
    return {'extract': '', 'image_url': ''}


def generate_author_info(book):
    """F625: 위키피디아 검색 결과 + 사용자 입력을 바탕으로 GPT에게 작가 정보를 JSON으로 요청한다.

    반환값: {'author_info': str, 'author_works': str, 'author_image_url': str}
    """
    wiki = search_wikipedia(book.author)
    result = {'author_info': '', 'author_works': '', 'author_image_url': wiki['image_url']}

    client = _client()
    if client is None:
        result['author_info'] = wiki['extract']
        return result

    prompt = (
        '다음 정보를 참고하여 작가에 대한 소개와 대표 작품 목록을 작성해 주세요.\n'
        f'- 작가 이름: {book.author}\n'
        f'- 등록된 도서 제목: {book.title}\n'
        f'- 도서 설명: {book.description}\n'
        f'- 위키피디아 검색 결과: {wiki["extract"] or "(검색 결과 없음)"}\n\n'
        '반드시 아래 JSON 형식으로만 응답하세요.\n'
        '{"author_info": "작가 소개 (한국어 3~4문장)", "author_works": ["대표작1", "대표작2", "대표작3"]}'
    )
    try:
        response = client.chat.completions.create(
            model=TEXT_MODEL,
            messages=[
                {'role': 'system', 'content': '당신은 도서와 작가 정보를 정리하는 전문 사서입니다. JSON으로만 답합니다.'},
                {'role': 'user', 'content': prompt},
            ],
            response_format={'type': 'json_object'},
        )
        data = json.loads(response.choices[0].message.content)
        works = data.get('author_works', [])
        if isinstance(works, list):
            works = ', '.join(str(w) for w in works)
        result['author_info'] = data.get('author_info', '') or wiki['extract']
        result['author_works'] = works
    except Exception:  # noqa: BLE001 - 외부 API 오류로 서비스가 중단되지 않도록
        logger.exception('작가 정보 생성 실패')
        result['author_info'] = wiki['extract']
    return result


def extract_keywords(thread):
    """F626: 도서 제목, 저자, 쓰레드 감정을 분석하여 키워드 5개를 추출한다."""
    client = _client()
    if client is None:
        return None
    prompt = (
        '아래 독서 기록의 감정과 분위기를 분석하여 이미지로 표현하기 좋은 키워드 5개를 뽑아 주세요.\n'
        f'- 도서 제목: {thread.book.title}\n'
        f'- 저자: {thread.book.author}\n'
        f'- 쓰레드 제목: {thread.title}\n'
        f'- 쓰레드 내용: {thread.content}\n\n'
        '반드시 다음 JSON 형식으로만 응답하세요. 키워드는 영어로 작성합니다.\n'
        '{"keywords": ["k1", "k2", "k3", "k4", "k5"]}'
    )
    try:
        response = client.chat.completions.create(
            model=TEXT_MODEL,
            messages=[{'role': 'user', 'content': prompt}],
            response_format={'type': 'json_object'},
        )
        keywords = json.loads(response.choices[0].message.content).get('keywords', [])
        return [str(k) for k in keywords][:5] or None
    except Exception:  # noqa: BLE001
        logger.exception('키워드 추출 실패')
        return None


def build_image_prompt(thread, keywords):
    """추출한 키워드를 기반으로 이미지 생성 프롬프트를 작성한다."""
    return (
        'A book cover style digital illustration for a reading journal entry. '
        f'Inspired by the book "{thread.book.title}" by {thread.book.author}. '
        f'Visual keywords: {", ".join(keywords)}. '
        'Symbolic, atmospheric, rich colors, no text, no letters, no watermark.'
    )


def generate_cover_image(thread):
    """F626: 키워드 추출 -> 프롬프트 작성 -> DALL-E 3 이미지 생성 -> thread.cover_image 저장.

    성공 시 True 반환.
    """
    client = _client()
    if client is None:
        return False
    keywords = extract_keywords(thread)
    if not keywords:
        return False
    try:
        response = client.images.generate(
            model=IMAGE_MODEL,
            prompt=build_image_prompt(thread, keywords),
            size='1024x1024',
            n=1,
            response_format='b64_json',
        )
        image_data = base64.b64decode(response.data[0].b64_json)
    except Exception:  # noqa: BLE001
        logger.exception('커버 이미지 생성 실패')
        return False
    thread.cover_image.save(f'thread_{thread.pk}.png', ContentFile(image_data), save=True)
    return True
