# No third-party dependencies: the service uses only the Python standard library.
FROM python:3.12-alpine
WORKDIR /app
COPY app.py ./
ENV PORT=8080
EXPOSE 8080
CMD ["python", "-u", "app.py"]
