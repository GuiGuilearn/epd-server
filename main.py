import os
from PIL import Image, ImageFilter, ImageEnhance


def process_image_magazine_grade(input_path, output_bmp_path, output_bin_path,
                                 target_width=800, target_height=480, style='blur'):
    """
    【工业杂志级 - 零条纹高频调制抖动算法】
    """
    # 1. 读入原图并进行强力色彩前置调优
    img_src = Image.open(input_path).convert("RGB")

    # 【极致细腻优化一】：大幅度增强对比度
    # 知其所以然：拉开明暗反差，减少过渡极慢的灰度带，从根本上消灭共振条纹的温床
    img_src = ImageEnhance.Contrast(img_src).enhance(1.45)  # 提升45%对比度
    img_src = ImageEnhance.Sharpness(img_src).enhance(1.3)  # 适度锐化边缘，让人物更清晰

    # 2. 画布自适应计算
    src_w, src_h = img_src.size
    canvas = Image.new("RGB", (target_width, target_height), color=(0, 0, 0))

    ratio_src = src_w / src_h
    ratio_tar = target_width / target_height

    if ratio_src > ratio_tar:
        fit_w = target_width
        fit_h = int(target_width / ratio_src)
    else:
        fit_h = target_height
        fit_w = int(target_height * ratio_src)

    img_resized = img_src.resize((fit_w, fit_h), Image.Resampling.LANCZOS)

    paste_x = (target_width - fit_w) // 2
    paste_y = (target_height - fit_h) // 2

    if style == 'blur':
        bg = img_src.resize((target_width, target_height), Image.Resampling.NEAREST)
        # 减小高斯模糊半径（过度太强反而容易生条纹，改为半径8）
        bg_blurred = bg.filter(ImageFilter.GaussianBlur(radius=8))
        bg_blurred.paste(img_resized, (paste_x, paste_y))
        canvas = bg_blurred
    else:
        # 如果是留黑，给底色一个纯白环境，这样对比度最高
        canvas = Image.new("RGB", (target_width, target_height), color=(255, 255, 255))
        canvas.paste(img_resized, (paste_x, paste_y))

    # 3. 转化为灰度图
    gray_img = canvas.convert("L")
    pixels = gray_img.load()

    # 【极致细腻优化二】：高频空间网格调制（模拟工业印刷网点）
    # 知其所以然：根据像素坐标的奇偶性，人为制造一个互相抵消的高频棋盘格震荡
    # 这能完美欺骗 Floyd-Steinberg 算法，强迫它吐出均匀无方向的沙粒，彻底碎化蚯蚓纹
    for y in range(target_height):
        for x in range(target_width):
            # 基于坐标的网格振荡器
            if (x + y) % 2 == 0:
                modulation = 6  # 奇数点加亮
            else:
                modulation = -6  # 偶数点变暗

            new_val = pixels[x, y] + modulation
            pixels[x, y] = max(0, min(255, new_val))  # 边界安全拦截

    # 4. 执行高精度 Floyd-Steinberg 抖动二值化
    dithered_img = gray_img.convert("1", dither=Image.Dither.FLOYDSTEINBERG)

    # 5. 保存归档
    dithered_img.save(output_bmp_path)
    print(f"✨ 工业级【极致细腻 - {style}】效果图已保存: {output_bmp_path}")

    raw_bytes = dithered_img.tobytes()
    with open(output_bin_path, "wb") as f:
        f.write(raw_bytes)
    print(f"💾 紧凑字节流已生成: {output_bin_path} ({len(raw_bytes)} 字节)")


if __name__ == "__main__":
    input_photo = "test.jpg"

    if not os.path.exists(input_photo):
        print("请确保项目根目录下有 test.jpg 原图！")
    else:
        process_image_magazine_grade(
            input_path=input_photo,
            output_bmp_path="epd_preview.bmp",
            output_bin_path="pic_data.bin",
            target_width=800,
            target_height=480,
            style='blur'  # 你也可以切换为 'pad' 看看另一种清爽的高对比度居中效果
        )