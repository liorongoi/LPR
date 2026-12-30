FROM platewise-offline:2.2.7-local
COPY http_server.py ports.py server.py /app/
COPY app.js index.html style.css /app/static/
COPY VERSION /app/VERSION
LABEL org.opencontainers.image.version="2.2.9"
ENV PLATEWISE_DATA=/data
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import os,urllib.request; urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://'+os.environ['PW_ADDRESS']+':'+os.environ['PLATEWISE_LOCAL_PORT']+'/health',timeout=3)"
CMD ["python","http_server.py"]
