"""Simple Flask web app for browsing quotes."""

from flask import Flask, request, jsonify, render_template_string
from src.db.connection import get_connection
from src.utils.normalize import normalize_text, compute_hash

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Philosopher Quotes</title>
    <style>
        * { box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
            color: #333;
        }
        h1 { text-align: center; margin-bottom: 30px; }
        .filters {
            display: flex;
            gap: 15px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }
        .filters select, .filters input[type="text"] {
            padding: 10px 15px;
            font-size: 16px;
            border: 1px solid #ddd;
            border-radius: 5px;
            background: white;
        }
        .filters select { min-width: 150px; }
        .filters input[type="text"] { min-width: 250px; }
        .stats {
            text-align: center;
            color: #666;
            margin-bottom: 20px;
        }
        .quote-card {
            background: white;
            padding: 20px;
            margin-bottom: 15px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .quote-text {
            font-size: 18px;
            line-height: 1.6;
            margin-bottom: 15px;
            font-style: italic;
        }
        .quote-text textarea {
            width: 100%;
            min-height: 100px;
            font-size: 16px;
            font-style: italic;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 4px;
            resize: vertical;
        }
        .quote-meta {
            display: flex;
            justify-content: space-between;
            align-items: center;
            color: #666;
            font-size: 14px;
            flex-wrap: wrap;
            gap: 10px;
        }
        .author { font-weight: bold; color: #2c5282; }
        .origin {
            background: #e2e8f0;
            padding: 3px 10px;
            border-radius: 12px;
            text-transform: capitalize;
        }
        .source-link {
            font-size: 12px;
            color: #718096;
            text-decoration: none;
            display: block;
            margin-top: 10px;
            word-break: break-all;
        }
        .source-link:hover { text-decoration: underline; }
        .pagination {
            display: flex;
            justify-content: center;
            gap: 10px;
            margin-top: 30px;
        }
        .pagination button {
            padding: 10px 20px;
            font-size: 16px;
            border: none;
            border-radius: 5px;
            background: #2c5282;
            color: white;
            cursor: pointer;
        }
        .pagination button:disabled {
            background: #ccc;
            cursor: not-allowed;
        }
        .pagination span {
            padding: 10px 20px;
            font-size: 16px;
        }
        .loading { text-align: center; padding: 40px; color: #666; }
        .btn {
            border: none;
            padding: 5px 10px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 12px;
            margin-left: 5px;
        }
        .delete-btn { background: #e53e3e; color: white; }
        .delete-btn:hover { background: #c53030; }
        .edit-btn { background: #3182ce; color: white; }
        .edit-btn:hover { background: #2c5282; }
        .save-btn { background: #38a169; color: white; }
        .save-btn:hover { background: #2f855a; }
        .cancel-btn { background: #718096; color: white; }
        .cancel-btn:hover { background: #4a5568; }
        .actions { display: flex; align-items: center; }
    </style>
</head>
<body>
    <h1>Philosopher Quotes</h1>

    <div class="filters">
        <input type="text" id="searchInput" placeholder="Search quotes..." onkeyup="handleSearch(event)">
        <select id="authorFilter">
            <option value="">All Authors</option>
        </select>
        <select id="originFilter">
            <option value="">All Origins</option>
            <option value="greek">Greek</option>
            <option value="roman">Roman</option>
            <option value="chinese">Chinese</option>
            <option value="persian">Persian</option>
        </select>
    </div>

    <div class="stats" id="stats">Loading...</div>

    <div id="quotes"></div>

    <div class="pagination">
        <button id="prevBtn" onclick="changePage(-1)">Previous</button>
        <span id="pageInfo">Page 1</span>
        <button id="nextBtn" onclick="changePage(1)">Next</button>
    </div>

    <script>
        let currentPage = 1;
        const perPage = 50;
        let totalPages = 1;
        let quotesData = {};
        let searchTimeout = null;

        function handleSearch(event) {
            // Debounce search - wait 300ms after user stops typing
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                currentPage = 1;
                loadQuotes();
            }, 300);
        }

        async function loadAuthors() {
            const res = await fetch('/api/authors');
            const authors = await res.json();
            const select = document.getElementById('authorFilter');
            authors.forEach(a => {
                const opt = document.createElement('option');
                opt.value = a;
                opt.textContent = a;
                select.appendChild(opt);
            });
        }

        async function loadQuotes() {
            const author = document.getElementById('authorFilter').value;
            const origin = document.getElementById('originFilter').value;
            const search = document.getElementById('searchInput').value.trim();

            const params = new URLSearchParams({
                page: currentPage,
                per_page: perPage
            });
            if (author) params.append('author', author);
            if (origin) params.append('origin', origin);
            if (search) params.append('search', search);

            document.getElementById('quotes').innerHTML = '<div class="loading">Loading...</div>';

            const res = await fetch('/api/quotes?' + params);
            const data = await res.json();

            totalPages = Math.ceil(data.total / perPage);

            // Store quotes data for editing
            quotesData = {};
            data.quotes.forEach(q => quotesData[q.id] = q);

            document.getElementById('stats').textContent =
                `Showing ${data.quotes.length} of ${data.total} quotes`;
            document.getElementById('pageInfo').textContent =
                `Page ${currentPage} of ${totalPages}`;

            document.getElementById('prevBtn').disabled = currentPage <= 1;
            document.getElementById('nextBtn').disabled = currentPage >= totalPages;

            const container = document.getElementById('quotes');
            container.innerHTML = data.quotes.map(q => renderQuoteCard(q)).join('');
        }

        function renderQuoteCard(q) {
            const sourceLink = q.source_url
                ? `<a href="${escapeHtml(q.source_url)}" target="_blank" class="source-link">Source: ${escapeHtml(q.source_url)}</a>`
                : '';

            return `
                <div class="quote-card" id="quote-${q.id}">
                    <div class="quote-text" id="text-${q.id}">"${escapeHtml(q.text)}"</div>
                    <div class="quote-meta">
                        <span>
                            <span class="author">${escapeHtml(q.author)}</span>
                            <span class="origin">${q.origin}</span>
                        </span>
                        <span class="actions">
                            <button class="btn edit-btn" onclick="editQuote(${q.id})">Edit</button>
                            <button class="btn delete-btn" onclick="deleteQuote(${q.id})">Delete</button>
                        </span>
                    </div>
                    ${sourceLink}
                </div>
            `;
        }

        function escapeHtml(text) {
            if (!text) return '';
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        function editQuote(id) {
            const q = quotesData[id];
            const textDiv = document.getElementById('text-' + id);
            const card = document.getElementById('quote-' + id);

            textDiv.innerHTML = `<textarea id="edit-text-${id}">${escapeHtml(q.text)}</textarea>`;

            // Replace buttons
            const actions = card.querySelector('.actions');
            actions.innerHTML = `
                <button class="btn save-btn" onclick="saveQuote(${id})">Save</button>
                <button class="btn cancel-btn" onclick="cancelEdit(${id})">Cancel</button>
            `;
        }

        function cancelEdit(id) {
            const q = quotesData[id];
            const textDiv = document.getElementById('text-' + id);
            const card = document.getElementById('quote-' + id);

            textDiv.innerHTML = `"${escapeHtml(q.text)}"`;

            const actions = card.querySelector('.actions');
            actions.innerHTML = `
                <button class="btn edit-btn" onclick="editQuote(${id})">Edit</button>
                <button class="btn delete-btn" onclick="deleteQuote(${id})">Delete</button>
            `;
        }

        async function saveQuote(id) {
            const textarea = document.getElementById('edit-text-' + id);
            const newText = textarea.value.trim();

            if (!newText) {
                alert('Quote text cannot be empty');
                return;
            }

            const res = await fetch('/api/quotes/' + id, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: newText })
            });

            if (res.ok) {
                quotesData[id].text = newText;
                cancelEdit(id);
            } else {
                const err = await res.json();
                alert('Error saving: ' + (err.error || 'Unknown error'));
            }
        }

        async function deleteQuote(id) {
            if (!confirm('Delete this quote?')) return;
            await fetch('/api/quotes/' + id, { method: 'DELETE' });
            document.getElementById('quote-' + id).remove();
            delete quotesData[id];
        }

        function changePage(delta) {
            currentPage += delta;
            loadQuotes();
        }

        document.getElementById('authorFilter').addEventListener('change', () => {
            currentPage = 1;
            loadQuotes();
        });
        document.getElementById('originFilter').addEventListener('change', () => {
            currentPage = 1;
            loadQuotes();
        });

        loadAuthors();
        loadQuotes();
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/quotes')
def get_quotes():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    author = request.args.get('author', '')
    origin = request.args.get('origin', '')
    search = request.args.get('search', '').strip()

    offset = (page - 1) * per_page

    # Build query
    conditions = []
    params = []

    if author:
        conditions.append("author = %s")
        params.append(author)
    if origin:
        conditions.append("author_origin = %s")
        params.append(origin)
    if search:
        conditions.append("text ILIKE %s")
        params.append(f"%{search}%")

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    with get_connection() as conn:
        # Get total count
        count_query = f"SELECT COUNT(*) as cnt FROM quotes {where_clause}"
        result = conn.execute(count_query, params)
        total = result.fetchone()["cnt"]

        # Get quotes
        query = f"""
            SELECT id, text, author, author_origin, source_url
            FROM quotes
            {where_clause}
            ORDER BY id
            LIMIT %s OFFSET %s
        """
        result = conn.execute(query, params + [per_page, offset])
        quotes = [
            {
                "id": row["id"],
                "text": row["text"],
                "author": row["author"],
                "origin": row["author_origin"],
                "source_url": row["source_url"]
            }
            for row in result.fetchall()
        ]

    return jsonify({"quotes": quotes, "total": total, "page": page})


@app.route('/api/authors')
def get_authors():
    with get_connection() as conn:
        result = conn.execute(
            "SELECT DISTINCT author FROM quotes ORDER BY author"
        )
        authors = [row["author"] for row in result.fetchall()]
    return jsonify(authors)


@app.route('/api/quotes/<int:quote_id>', methods=['PUT'])
def update_quote(quote_id):
    data = request.get_json()
    new_text = data.get('text', '').strip()

    if not new_text:
        return jsonify({"error": "Text cannot be empty"}), 400

    # Recalculate normalized text and hash
    text_normalized = normalize_text(new_text)
    content_hash = compute_hash(text_normalized)

    with get_connection() as conn:
        try:
            conn.execute("""
                UPDATE quotes
                SET text = %s, text_normalized = %s, content_hash = %s
                WHERE id = %s
            """, (new_text, text_normalized, content_hash, quote_id))
            conn.commit()
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    return jsonify({"success": True})


@app.route('/api/quotes/<int:quote_id>', methods=['DELETE'])
def delete_quote(quote_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM quotes WHERE id = %s", (quote_id,))
        conn.commit()
    return jsonify({"success": True})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
