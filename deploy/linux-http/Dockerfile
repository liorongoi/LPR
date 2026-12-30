FROM platewise-offline:2.2.7-local
COPY http_server.py ports.py /app/
ENV PLATEWISE_DATA=/data
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import os,urllib.request; urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://'+os.environ['PW_ADDRESS']+':'+os.environ['PLATEWISE_LOCAL_PORT']+'/health',timeout=3)"
CMD ["python","http_server.py"]
