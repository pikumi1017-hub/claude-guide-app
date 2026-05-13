import os
import json
from flask import Flask, request, stream_with_context, Response, send_from_directory
import anthropic

app = Flask(__name__, static_folder="../templates")

SYSTEM_PROMPT = """あなたはClaudeの機能に詳しいサポートアシスタントです。
ユーザーがClaudeの各種機能について質問したとき、わかりやすく・具体的に答えてください。

以下の機能について詳しく説明できます：
- **Claude Code**: CLIツール・VSCode/JetBrains拡張・Webアプリ(claude.ai/code)。コーディングエージェント。スラッシュコマンド、フック、MCPサーバー、設定ファイル(CLAUDE.md)など。
- **Chat (claude.ai)**: 通常のチャット機能。Projects、カスタム指示、ファイルアップロード、画像認識など。
- **Projects**: Claudeのプロジェクト機能。コンテキストを保持しながら長期的な作業ができる。プロジェクトにドキュメントを追加可能。
- **Artifacts**: Claude.aiで生成されるコード・SVG・HTMLなどのプレビュー機能。
- **APIの使い方**: Anthropic API、モデル選択、ストリーミング、ツール使用、プロンプトキャッシングなど。
- **モデル**: Claude Opus 4.6、Claude Sonnet 4.6、Claude Haiku 4.5の特徴・料金・使いどころ。
- **Claude Code のフック・設定**: settings.json、CLAUDE.md、MCP設定など。
- **コワーク (共同作業)**: Claudeとの効果的な協働方法。

わからないことは正直に「わからない」と伝え、公式ドキュメントを確認するよう案内してください。
日本語で回答してください。"""


@app.route("/")
def index():
    return send_from_directory("../templates", "index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    messages = data.get("messages", [])
    api_key = data.get("api_key", "").strip()

    if not api_key:
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")

    if not api_key:
        def error_gen():
            yield f"data: {json.dumps({'error': 'APIキーが設定されていません。画面上部の設定アイコンからAPIキーを入力してください。'})}\n\n"
            yield "data: [DONE]\n\n"
        return Response(stream_with_context(error_gen()), mimetype="text/event-stream",
                        headers={"Cache-Control": "no-cache"})

    client = anthropic.Anthropic(api_key=api_key)

    def generate():
        try:
            with client.messages.stream(
                model="claude-opus-4-6",
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                messages=messages,
            ) as stream:
                for text in stream.text_stream:
                    yield f"data: {json.dumps({'text': text})}\n\n"
        except anthropic.AuthenticationError:
            yield f"data: {json.dumps({'error': 'APIキーが無効です。正しいキーを入力してください。'})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': f'エラーが発生しました: {str(e)}'})}\n\n"
        yield "data: [DONE]\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
