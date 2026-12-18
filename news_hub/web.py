from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Flask, render_template, request

from .collect import normalize
from .store import now, read_dashboard

app = Flask(__name__)
VN = ZoneInfo('Asia/Ho_Chi_Minh')
STOP_WORDS = set('nhung chiec dang duoc trong theo tung viet nam them nhat moi cua cho voi nha '
                 'truoc nhieu sau den cac trong mot tai sang tuong tren vao hay khi nay nhung '
                 'the gioi ngay vi sao chuyen hom nay nam 2026 2025 ve len tro lai'.split())


def title_terms(title):
    normalized = f' {normalize(title)} '
    for phrase in ('tri tue nhan tao', 'bien doi khi hau', 'thi truong chung khoan', 'tin moi nhat'):
        normalized = normalized.replace(f' {phrase} ', ' ')
    return {term for term in normalized.split() if len(term) >= 3 and term not in STOP_WORDS}


def related(left, right):
    common = len(left & right)
    return (common >= 3 and common / min(len(left), len(right)) >= 0.65
            and common / len(left | right) >= 0.35)


def deduplicate(articles):
    unique = {}
    for article in articles:
        key = normalize(article['title']) or article['url']
        if key not in unique:
            unique[key] = article
            continue
        current = unique[key]
        best = max((current, article), key=lambda item: (
            ('title', 'feed', 'article', 'ai').index(item['summary_kind']), item['published'],
        ))
        topic_tags = {**article['topic_tags'], **current['topic_tags']}
        unique[key] = {**best, 'published': current['published'],
                       'topics': list(topic_tags), 'topic_tags': topic_tags}
    return list(unique.values())


def story_groups(articles, topics):
    groups = []
    for article in articles:
        words = title_terms(article['title'])
        group = next((group for group in groups
                      if set(group[0]['topics']) & set(article['topics'])
                      and related(title_terms(group[0]['title']), words)), None)
        if group is None:
            groups.append([article])
        else:
            group.append(article)
    ranked = sorted(groups, key=lambda group: (
        len({normalize(article['publisher']) for article in group}),
        len(group),
        group[0]['published'],
    ), reverse=True)
    featured = [group for group in ranked if len(group) > 1]
    featured_urls = {article['url'] for group in featured for article in group}
    for topic in topics:
        article = next((article for article in articles if topic['id'] in article['topics']
                        and article['url'] not in featured_urls), None)
        if article:
            featured.append([article])
            featured_urls.add(article['url'])
    return featured


def story_excerpt(group):
    excerpts = []
    publishers = set()
    for index, article in enumerate(group, 1):
        publisher = normalize(article['publisher'])
        if article['summary'] and publisher not in publishers:
            excerpts.append((index, article))
            publishers.add(publisher)
        if len(excerpts) == 2:
            break
    return excerpts or [(1, group[0])]


def date_label(value):
    date = datetime.fromisoformat(value).astimezone(VN)
    today = now().astimezone(VN).date()
    prefix = 'Hôm nay' if date.date() == today else date.strftime('%d/%m')
    return f"{prefix} · {date.strftime('%H:%M')}"


app.jinja_env.filters['date_label'] = date_label
app.jinja_env.filters['story_excerpt'] = story_excerpt


@app.after_request
def page_headers(response):
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; img-src 'self' data:; object-src 'none'; "
        "base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
    )
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    return response


@app.get('/healthz')
def health():
    return {'status': 'ok'}


@app.get('/')
def dashboard():
    configs, articles, status = read_dashboard()
    articles = deduplicate(articles)
    topic_map = {topic['id']: topic for topic in configs}
    topic_counts = Counter(key for article in articles for key in article['topics'])
    selected = request.args.get('topic', '')
    if selected not in topic_map:
        selected = ''
    query = request.args.get('q', '').strip()[:150]
    selected_tag = request.args.get('tag', '').strip()[:150]
    since = request.args.get('since', '')
    days = {'1': 1, '3': 3, '7': 7}.get(since)
    date = now().astimezone(VN)
    weekday = ('Thứ hai', 'Thứ ba', 'Thứ tư', 'Thứ năm', 'Thứ sáu', 'Thứ bảy', 'Chủ nhật')[date.weekday()]
    filtered = []
    for article in articles:
        keys = [selected] if selected and selected in article['topics'] else article['topics'] if not selected else []
        if not keys:
            continue
        tags = list(dict.fromkeys(tag for key in keys for tag in article['topic_tags'][key]))
        if selected_tag and not any(tag == selected_tag or tag.startswith(selected_tag + '/') for tag in tags):
            continue
        searchable = normalize(' '.join([article['title'], article['summary'], article['publisher'], *tags]))
        if query and not all(term in searchable for term in normalize(query).split()):
            continue
        if days and (now() - datetime.fromisoformat(article['published'])).total_seconds() > days * 86400:
            continue
        filtered.append({**article, 'display_tags': tags, 'display_topic': topic_map[keys[0]]})

    view = request.args.get('view', '')
    groups = story_groups(filtered, [topic_map[selected]] if selected else configs)
    return render_template(
        'dashboard.html', topics=configs, counts=topic_counts, topic_map=topic_map,
        articles=filtered, total=len(articles), publishers=len({article['publisher'] for article in articles}),
        status=status, selected=selected, selected_tag=selected_tag, query=query, since=since if days else '',
        groups=groups[:8], date_label=f"{weekday}, {date.strftime('%d/%m/%Y')}", latest=view == 'latest',
        filtered=bool(selected or selected_tag or query or days),
    )
