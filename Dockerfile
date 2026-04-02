# 评审答辩AI陪练系统 - Docker镜像

FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目文件
COPY . .

# 创建数据目录
RUN mkdir -p data

# 暴露端口
EXPOSE 5000

# 环境变量
ENV FLASK_APP=web.py
ENV FLASK_ENV=production

# 启动命令
CMD ["python", "web.py", "--host", "0.0.0.0", "--port", "5000"]