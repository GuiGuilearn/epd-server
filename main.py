import os
import io
import random
from flask import Flask, request, send_file, render_template_string, jsonify, abort

app = Flask(__name__)

# 设定水墨屏物理分辨率（以7.5寸为例：800x480）
TARGET_WIDTH = 800
TARGET_HEIGHT = 480
BIN_FILE_NAME = "pic_data.bin"
DATA_DIR = os.path.dirname(os.path.abspath(__file__))


def run_high_frequency_dither(image_stream):
    """
    专家级算法内核：自适应画布 + 高频网格振荡抗共振抖动
    知其所以然：直接在内存文件流(BytesIO)中完成复杂的图像矩阵计算，不产生任何磁盘碎片，速度极快
    """
    from PIL import Image, ImageFilter

    # 1. 读入手机上传的彩色原图
    img = Image.open(image_stream).convert("RGB")

    # 2. 方案B：高斯模糊背景填充 (自适应画布比例，防止画面变形) [cite: 44]
    bg = img.resize((TARGET_WIDTH, TARGET_HEIGHT)).filter(ImageFilter.GaussianBlur(15))
    img.thumbnail((TARGET_WIDTH, TARGET_HEIGHT), Image.Resampling.LANCZOS)
    offset = ((TARGET_WIDTH - img.width) // 2, (TARGET_HEIGHT - img.height) // 2)
    bg.paste(img, offset)

    # 3. 灰度化
    gray_img = bg.convert("L")
    pixels = gray_img.load()

    # 4. 高频棋盘格网格振荡（消除低频蚯蚓条纹共振） [cite: 54]
    for y in range(TARGET_HEIGHT):
        for x in range(TARGET_WIDTH):
            modulation = 6 if (x + y) % 2 == 0 else -6
            pixels[x, y] = max(0, min(255, pixels[x, y] + modulation))

    # 5. 触发 Floyd-Steinberg 误差扩散二值化 [cite: 54]
    dithered = gray_img.convert("1", dither=Image.Dither.FLOYDSTEINBERG)

    # 6. 打包为 1-bit 紧凑二进制字节流（800x480/8 = 48000 字节）
    return dithered.tobytes()


# --- 🎯 现代全栈物联网 Web 接口层 ---

# 专为手机访问设计的“极简控制面板”HTML
HTML_PAGE = '''
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>水墨相框控制中心</title>
    <style>
        body { font-family: -apple-system, sans-serif; text-align: center; padding: 20px; background: #f4f4f9; color: #333; }
        .card { background: white; padding: 30px; border-radius: 16px; box-shadow: 0 4px 15px rgba(0,0,0,0.05); display: inline-block; max-width: 90%; }
        h2 { margin-top: 0; color: #111; }
        input[type="file"] { margin: 20px 0; font-size: 14px; }
        button { background: #007bff; color: white; border: none; padding: 12px 28px; border-radius: 50px; font-size: 16px; cursor: pointer; transition: 0.2s; }
        button:hover { background: #0056b3; }
    </style>
</head>
<body>
    <div class="card">
        <h2>🖼️ 智能水墨相框控制中心</h2>
        <p style="color: #666; font-size: 14px;">手机拍摄或选择任意比例彩色原图，云端将自动重计算分发</p>
        <form action="/api/v1/upload" method="post" enctype="multipart/form-data">
            <input type="file" name="image" accept="image/*" required><br>
            <button type="submit">开始云端重计算</button>
        </form>
    </div>
</body>
</html>
'''


@app.route('/', methods=['GET'])
def index():
    """手机浏览器访问根目录，弹出上传控制界面"""
    return render_template_string(HTML_PAGE)


@app.route('/api/v1/upload', methods=['POST'])
def upload_image():
    """接口：接收手机上传的彩色原图，并立刻在内存中触发抖动算法，刷新覆盖 pic_data.bin"""
    if 'image' not in request.files:
        return jsonify({"error": "No image file uploaded"}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({"error": "Empty filename"}), 400

    try:
        # 将手机传来的文件流直接送入算法内核
        image_stream = io.BytesIO(file.read())
        raw_bytes = run_high_frequency_dither(image_stream)

        # 将计算好的 46KB 二进制紧凑点阵固化在服务器根目录
        bin_path = os.path.join(DATA_DIR, BIN_FILE_NAME)
        with open(bin_path, "wb") as f:
            f.write(raw_bytes)

        return "<h3>🎉 云端重计算成功！新版 1-bit 数据流已就绪，相框在下次唤醒时将无感自动同步。</h3><br><a href='/'>返回继续上传</a>"
    except Exception as e:
        return jsonify({"error": f"Algorithm runtime failed: {str(e)}"}), 500


@app.route('/api/v1/frame/image', methods=['GET'])
def get_latest_image():
    """接口：专供 ESP32 单片机无线抓图"""
    bin_path = os.path.join(DATA_DIR, BIN_FILE_NAME)
    if os.path.exists(bin_path):
        # as_attachment=True 强制让网络传输以“纯粹二进制流”方式进行，降低 ESP32 解析协议头的负担
        return send_file(bin_path, mimetype='application/octet-stream', as_attachment=True)
    else:
        return abort(404, description="No image data template ready.")


if __name__ == '__main__':
    # 工业界铁律：在需要公网或局域网访问时，必须监听 0.0.0.0，端口设为物联网常用的 8080
    app.run(host='0.0.0.0', port=8080, debug=False)