from setuptools import setup, find_packages

setup(
    name="zhouyi",
    version="3.0.0",
    description="周易综合术数平台 - 覆盖十二大术数体系的综合排盘与预测平台",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        line.strip()
        for line in open("requirements.txt", encoding="utf-8")
        if line.strip() and not line.startswith("#")
    ],
    entry_points={
        "console_scripts": [
            "zhouyi=zhouyi.app:main",
        ],
    },
)
