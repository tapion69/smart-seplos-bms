FROM python:3.13-slim-bookworm
RUN pip install --no-cache-dir aiobmsble==1.0.0b6 paho-mqtt==2.1.0
WORKDIR /app
COPY main.py metrics.py recovery.py slots.py advanced.py precision.py /app/
ENV PYTHONUNBUFFERED=1 DBUS_SYSTEM_BUS_ADDRESS=unix:path=/run/dbus/system_bus_socket
CMD ["python", "-u", "/app/main.py"]
