import os
import io
from flask import Flask, request, send_file, render_template_string, jsonify
from PIL import Image, ImageOps, ImageFilter

app = Flask(__name__)

# 定义水墨屏固定的物理分辨率（以7.5寸为例：800x480）
TARGET_WIDTH = 800
TARGET_HEIGHT = 480
BIN_FILE_PATH = "latest_frame.bin"


def run_high_frequency_dither(image_path_or_stream):
    """
    专家级算法：高频调制抗共振水墨屏抖动内核
    知其所以然：在云端直接将任意比例的彩色原图，自适应转化为极致细腻的 1-bit 字节流
    """
    # 1. 读取并自适应高斯模糊背景填充 (Blur Padding)
    img = Image.open(image_path_or_stream).convert("RGB")
    bg = img.resize((TARGET_WIDTH, TARGET_HEIGHT)).filter(ImageFilter.GaussianBlur(15))

    # 2. 等比例缩放原图
    img.thumbnail((TARGET_WIDTH, TARGET_HEIGHT), Image.Resampling.LANCZOS)

    # 3. 居中合成
    offset = ((TARGET_WIDTH - img.width) // 2, (TARGET_HEIGHT - img.height) // 2)
    bg.paste(img, offset)

    # 4. 灰度化与高频格栅噪声调制（消除蚯蚓纹共振）
    gray_img = bg.convert("L")
    pixels = gray_img.load()
    for y in range(TARGET_HEIGHT):
        for x in range(TARGET_WIDTH):
            # 奇偶坐标相间制造高频振荡，打破 Floyd-Steinberg 固有数学比例的排队规律
            modulation = 6 if (x + y) % 2 == 0 else -6
            pixels[x, y] = max(0, min(255, pixels[x, y] + modulation))

    # 5. 调用 Floyd-Steinberg 误差扩散算法
    dithered = gray_img.convert("1", dither=Image.Dither.FLOYDSTEINBERG)

    # 6. 将 1-bit 位图强转为单片机最爱的二进制紧凑字节流 (每8个像素打包成1个Byte)
    return dithered.tobytes()


# --- Web 路由接口设计 ---

# 简易的前端控制网页：允许手机直接访问并上传照片
HTML_PAGE = '''
<!#DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>智能水墨相框控制中心</title>
    <style>
        body { font-family: sans-serif; text-align: center; padding: 20px; background: #f4f4f9; }
        .card { background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); display: inline-block; }
        input[type="file"] { margin: 20px 0; }
        button { background: #007bff; color: white; border: none; padding: 10px 20px; border-radius: 50px; font-size: 16px; cursor: pointer; }
    </style>
</head>
<body>
    <div class="card">
        <h2>🖼️ 上传艺术照片到相框</h2>
        <form action="/api/v1/upload" method="post" enctype="multipart/form-data">
            <input type="file" name="image" accept="image/*" required><br>
            <button type="submit">开始云端重计算分发</button>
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
    """接口：接收手机传来的彩色原图，在内存中直接触发算法计算并固化存储"""
    if 'image' not in request.files:
        return jsonify({"error": "No image file uploaded"}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({"error": "Empty filename"}), 400

    try:
        # 知其所以然：直接在内存里读入文件流(BytesIO)，不产生磁盘碎片，速度极快
        image_stream = io.BytesIO(file.read())
        raw_bytes = run_high_frequency_dither(image_stream)

        # 将计算好的 46KB 二进制密文保存在服务器上，等待单片机来拿
        with open(BIN_FILE_PATH, "wb") as f:
            f.write(raw_bytes)

        return "🎉 云端算法处理成功！相框将在下次唤醒时自动无感更新。"
    except Exception as e:
        return jsonify({"error": f"Algorithm failed: {str(e)}"}), 500


@app.route('/api/v1/frame/image', methods=['GET'])
def get_latest_image():
    """接口：专供 ESP32 单片机无线抓图"""
    if os.path.exists(BIN_FILE_PATH):
        return send_file(BIN_FILE_PATH, mimetype='application/octet-stream', as_attachment=True)
    return abort(404, description="No image data template ready.")


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=False)