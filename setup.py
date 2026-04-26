from setuptools import setup, find_packages

setup(
    name="qa-agent",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "python-gitlab>=4.4.0",
        "python-dotenv>=1.0.1",
        "anthropic>=0.28.0",
        "openai>=1.35.3",
        "google-generativeai>=0.7.2",
        "requests>=2.32.3",
        "rich>=13.7.1",
        "click>=8.1.7",
        "tenacity>=8.3.0",
    ],
    entry_points={
        "console_scripts": [
            "qa-agent=src.cli:main",
        ]
    },
    python_requires=">=3.10",
)
