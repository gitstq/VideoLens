"""
VideoLens - 轻量级本地视频智能搜索与摘要分析引擎
包安装配置文件
"""

from setuptools import setup, find_packages

setup(
    name="video-lens",
    version="1.0.0",
    description="轻量级本地视频智能搜索与摘要分析引擎",
    long_description=open("README.md", encoding="utf-8").read() if __import__("os").path.exists("README.md") else "",
    long_description_content_type="text/markdown",
    author="VideoLens Contributors",
    license="MIT",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "click>=8.0",
        "Pillow>=9.0",
        "rich>=13.0",
    ],
    extras_require={
        "ocr": ["pytesseract>=0.3.10"],
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "video-lens=videolens.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Video",
        "Topic :: Utilities",
    ],
)
