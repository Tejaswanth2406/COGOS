from setuptools import setup, find_packages

setup(
    name="cogos",
    version="1.0.0",
    description="Cognitive Operating System — a layered cognitive architecture in Python",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "anthropic>=0.25.0",
        "pydantic>=2.0.0",
        "aiofiles>=23.0.0",
        "python-dotenv>=1.0.0",
        "rich>=13.0.0",
        "networkx>=3.0",
        "numpy>=1.24.0",
    ],
    extras_require={
        "dev": ["pytest>=7.4.0", "pytest-asyncio>=0.23.0"],
    },
    entry_points={
        "console_scripts": ["cogos=cogos.main:main"],
    },
)
