# AFU FX 演示素材定义（全部为程序生成的原创图形，见 tools/generate_demo_assets.py）
#
# 这些素材只服务于演示工程/自动化测试，不属于 AFU FX 核心库。
# 如果你只复制核心库到自己的项目，请不要复制 game/demo/ 与 game/dev_tests/。

layeredimage hero:
    group base:
        attribute plain default:
            "demo/assets/hero_base_plain.png"
        attribute coat:
            "demo/assets/hero_base_coat.png"

    group glasses:
        attribute glasseson default:
            "demo/assets/hero_glasses.png"
        attribute glassesoff:
            Null()

    group effect auto:
        attribute neutral default:
            Null()
        attribute blush:
            "demo/assets/hero_blush.png"


# 带内部 xoffset / yoffset 的 layeredimage（测试偏移同步）
layeredimage hero_offset:
    always "demo/assets/hero_base_plain.png"
    xoffset 37
    yoffset -21


# 第二阶段场景级演出用的两个独立普通图片 tag
image cast_left = "demo/assets/cast_left.png"
image cast_right = "demo/assets/cast_right.png"

# 非纯色混合层用的程序化彩色纹理
image tex_glow = "demo/assets/texture_glow.png"

# 与立绘画布同尺寸的 alpha 遮罩（只作用于嘴/脸颊区域）
image mask_mouth = "demo/assets/mask_mouth.png"

# 演示背景
image bg_demo = "demo/assets/bg_demo.png"
