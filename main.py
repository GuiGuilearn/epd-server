import os
from PIL import Image


def process_image_for_epd(input_path, output_bmp_path, output_bin_path, target_width=800, target_height=480):
    """
    【电脑端/云端核心算法】将彩色照片处理为适合水墨屏的 1-bit 二进制字节流
    target_width & target_height: 根据你购买的屏幕分辨率调整（7.5寸通常是 800x480）
    """
    # 1. 打开并等比例裁剪/缩放图片（知其所以然：避免画面拉伸变形）
    img = Image.open(input_path)
    img_ratio = img.width / img.height
    target_ratio = target_width / target_height

    if img_ratio > target_ratio:
        # 图片过宽，裁剪左右
        new_width = int(target_ratio * img.height)
        left = (img.width - new_width) // 2
        img = img.crop((left, 0, left + new_width, img.height))
    else:
        # 图片过高，裁剪上下
        new_height = int(img.width / target_ratio)
        top = (img.height - new_height) // 2
        img = img.crop((0, top, img.width, top + new_height))

    img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)

    # 2. 转化为灰度图，并应用 Floyd-Steinberg 抖动算法转换为 1-bit(黑白) 位图
    gray_img = img.convert("L")
    dithered_img = gray_img.convert("1", dither=Image.Dither.FLOYDSTEINBERG)

    # 保存一张 BMP 供你在 Windows 电脑上直观预览效果
    dithered_img.save(output_bmp_path)
    print(f"🎉 抖动效果图已保存至: {output_bmp_path} (双击它可以预览水墨屏艺术效果)")

    # 3. 将 1-bit 位图转化为单片机直接可读的紧凑二进制字节流（每 8 个像素打包成 1 个字节）
    raw_bytes = dithered_img.tobytes()

    with open(output_bin_path, "wb") as f:
        f.write(raw_bytes)
    print(f"💾 单片机点阵数据流已生成: {output_bin_path} (大小: {len(raw_bytes)} 字节)")


# --- 运行测试 ---
if __name__ == "__main__":
    input_photo = "test.jpg"

    # 知其所以然：如果目录下没有 test.jpg，代码自动生成一个浅蓝色色块照片防止崩溃
    if not os.path.exists(input_photo):
        test_img = Image.new("RGB", (1200, 800), color=(135, 206, 250))
        test_img.save(input_photo)
        print("提示：未在根目录下找到 test.jpg，已自动生成测试原图。")

    process_image_for_epd(
        input_path=input_photo,
        output_bmp_path="epd_preview.bmp",  # 电脑预览图
        output_bin_path="pic_data.bin",  # 准备传给单片机的文件
        target_width=800,  # 分辨率宽
        target_height=480  # 分辨率高
    )