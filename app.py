import os
import tempfile
import zipfile
from pathlib import Path
from flask import Flask, request, jsonify, send_file, render_template
from markitdown import MarkItDown

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB

ALLOWED_EXTENSIONS = {
    'pdf', 'docx', 'doc', 'pptx', 'ppt', 'xlsx', 'xls',
    'html', 'htm', 'csv', 'json', 'xml', 'zip',
    'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp', 'tiff',
    'mp3', 'wav', 'ogg', 'm4a', 'epub', 'msg'
}

md_converter = MarkItDown()


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/convert', methods=['POST'])
def convert():
    if 'file' not in request.files:
        return jsonify({'error': '沒有上傳檔案'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '未選擇檔案'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': f'不支援的檔案格式，支援：{", ".join(sorted(ALLOWED_EXTENSIONS))}'}), 400

    suffix = '.' + file.filename.rsplit('.', 1)[1].lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name

    try:
        result = md_converter.convert(tmp_path)
        markdown_content = result.text_content
        return jsonify({
            'success': True,
            'filename': file.filename,
            'markdown': markdown_content,
            'length': len(markdown_content)
        })
    except Exception as e:
        return jsonify({'error': f'轉換失敗：{str(e)}'}), 500
    finally:
        os.unlink(tmp_path)


@app.route('/convert-url', methods=['POST'])
def convert_url():
    data = request.get_json()
    if not data or 'url' not in data:
        return jsonify({'error': '請提供 URL'}), 400

    url = data['url'].strip()
    if not url.startswith(('http://', 'https://')):
        return jsonify({'error': '請輸入有效的 URL（需以 http:// 或 https:// 開頭）'}), 400

    try:
        result = md_converter.convert(url)
        return jsonify({
            'success': True,
            'filename': url,
            'markdown': result.text_content,
            'length': len(result.text_content)
        })
    except Exception as e:
        return jsonify({'error': f'轉換失敗：{str(e)}'}), 500


@app.route('/download', methods=['POST'])
def download():
    data = request.get_json()
    if not data or 'markdown' not in data:
        return jsonify({'error': '無內容可下載'}), 400

    filename = data.get('filename', 'converted')
    base = Path(filename).stem
    md_filename = f"{base}.md"

    with tempfile.NamedTemporaryFile(delete=False, suffix='.md', mode='w', encoding='utf-8') as tmp:
        tmp.write(data['markdown'])
        tmp_path = tmp.name

    try:
        return send_file(
            tmp_path,
            as_attachment=True,
            download_name=md_filename,
            mimetype='text/markdown'
        )
    finally:
        os.unlink(tmp_path)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
