from __future__ import annotations
import asyncio

SERVICE_UUID = "a1b2c3d4-0001-4000-8000-00805f9b34fb"
CHAR_URL_UUID = "a1b2c3d4-0002-4000-8000-00805f9b34fb"

async def start_ble_advertiser(name: str, url: str, log=print):
    try:
        from bless import (BlessServer, GATTCharacteristicProperties,
                           GATTAttributePermissions)
    except Exception as e:
        log(f"BLE disabled — bless not available: {e}")
        while True:
            await asyncio.sleep(3600)

    try:
        server = BlessServer(name=name)
        def read_req(characteristic, **_): return characteristic.value
        def write_req(characteristic, value, **_): characteristic.value = value
        server.read_request_func = read_req
        server.write_request_func = write_req

        await server.add_new_service(SERVICE_UUID)
        await server.add_new_characteristic(
            SERVICE_UUID, CHAR_URL_UUID,
            GATTCharacteristicProperties.read | GATTCharacteristicProperties.notify,
            url.encode(), GATTAttributePermissions.readable,
        )
        await server.start()
        log(f"BLE advertising as {name!r}")
    except Exception as e:
        log(f"BLE advertise failed — {e}. radio off, no LE support, or stack busy.")

    while True:
        await asyncio.sleep(3600)
