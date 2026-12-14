import logging
import requests
import websockets
import asyncio
import random

from requests.auth import HTTPBasicAuth
from time import sleep

import pwnagotchi

requests.adapters.DEFAULT_RETRIES = 5  # increase retries number

ping_timeout = 180
ping_interval = 15
max_queue = 10000

min_sleep = 0.5
max_sleep = 5.0

# requests has no timeout by default, so a stuck bettercap response (process
# alive, connection accepted, but the specific request never completes) used
# to block the single-threaded main loop forever - not a crash, so nothing
# would recover it automatically, just a pwnagotchi that silently stops
# acting until manually restarted.
api_timeout = 30


def decode(r, verbose_errors=True):
    try:
        return r.json()
    except Exception as e:
        if r.status_code == 200:
            logging.error("error while decoding json: error='%s' resp='%s'" % (e, r.text))
        else:
            err = "error %d: %s" % (r.status_code, r.text.strip())
            if verbose_errors:
                logging.info(err)
            raise Exception(err)
        return r.text


class Client(object):
    def __init__(self, hostname='localhost', scheme='http', port=8081, username='user', password='pass'):
        self.hostname = hostname
        self.scheme = scheme
        self.port = port
        self.username = username
        self.password = password
        self.url = "%s://%s:%d/api" % (scheme, hostname, port)
        self.websocket = "ws://%s:%s@%s:%d/api" % (username, password, hostname, port)
        self.auth = HTTPBasicAuth(username, password)

        logging.info("connecting to %s ..." % self.url)

    # session takes optional argument to pull a sub-dictionary
    #  ex.: "session/wifi", "session/ble"
    def session(self, sess="session"):
        r = requests.get("%s/%s" % (self.url, sess), auth=self.auth, timeout=api_timeout)
        return decode(r)

    async def start_websocket(self, consumer):
        s = "%s/events" % self.websocket

        # More modern version of the approach below
        # logging.info("Creating new websocket...")
        # async for ws in websockets.connect(s):
        #     try:
        #         async for msg in ws:
        #             try:
        #                 await consumer(msg)
        #             except Exception as ex:
        #                     logging.debug("Error while parsing event (%s)", ex)
        #     except websockets.exceptions.ConnectionClosedError:
        #         sleep_time = max_sleep*random.random()
        #         logging.warning('Retrying websocket connection in {} sec'.format(sleep_time))
        #         await asyncio.sleep(sleep_time)
        #         continue

        # bettercap's local websocket can drop on its own for a second or two
        # (abnormal close 1006 / unexpected EOF) when the wifi driver stalls
        # under injection load - common on weak onboard chipsets like the
        # BCM43430 (Pi 3B, Pi Zero W/2 W). bettercap itself stays up and the
        # socket reconnects on the next try. The old handler restarted the
        # whole pwnagotchi process on the FIRST OSError, which turned those
        # transient hiccups into a restart every few minutes. Instead,
        # reconnect with backoff and only give up (restart) once the endpoint
        # has been unreachable for many consecutive attempts in a row - which
        # is what a genuinely dead bettercap looks like, and which a reconnect
        # cannot fix. A single successful connect resets the counter.
        reconnect_failures = 0
        max_reconnect_failures = 15
        while True:
            logging.info("[bettercap] creating new websocket...")
            try:
                async with websockets.connect(s, ping_interval=ping_interval, ping_timeout=ping_timeout,
                                              max_queue=max_queue) as ws:
                    # the endpoint answered, so it is alive again: forget past failures
                    reconnect_failures = 0
                    # listener loop
                    while True:
                        try:
                            async for msg in ws:
                                try:
                                    await consumer(msg)
                                except Exception as ex:
                                    logging.debug("[bettercap] error while parsing event (%s)", ex)
                        except websockets.ConnectionClosedError:
                            try:
                                pong = await ws.ping()
                                await asyncio.wait_for(pong, timeout=ping_timeout)
                                logging.warning('[bettercap] ping OK, keeping connection alive...')
                                continue
                            except:
                                sleep_time = min_sleep + max_sleep*random.random()
                                logging.warning('[bettercap] ping error - retrying connection in {} sec'.format(sleep_time))
                                await asyncio.sleep(sleep_time)
                                break
            except (ConnectionRefusedError, OSError) as e:
                reconnect_failures += 1
                sleep_time = min_sleep + max_sleep*random.random()
                logging.warning('[bettercap] endpoint unreachable (%s), reconnect %d/%d in %.1f sec ...',
                                type(e).__name__, reconnect_failures, max_reconnect_failures, sleep_time)
                if reconnect_failures >= max_reconnect_failures:
                    logging.error('[bettercap] endpoint unreachable for %d attempts in a row, restarting ...',
                                  reconnect_failures)
                    pwnagotchi.restart("AUTO")
                await asyncio.sleep(sleep_time)
                continue

    def run(self, command, verbose_errors=True):
        while True:
            try:
                r = requests.post("%s/session" % self.url, auth=self.auth, json={'cmd': command}, timeout=api_timeout)
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
                sleep_time = min_sleep + max_sleep*random.random()
                logging.warning("[bettercap] can't run my request (%s)... connection to the bettercap endpoint failed...", type(e).__name__)
                logging.warning('[bettercap] retrying run in {} sec'.format(sleep_time))
                sleep(sleep_time)
            else:
                break

        return decode(r, verbose_errors=verbose_errors)
