import asyncio
import time
from tkinter import Tk
from unittest.mock import Mock

import pytest

from async_tkinter_loop import async_handler, async_mainloop

TIMEOUT = 60


@pytest.mark.timeout(TIMEOUT)
def test_async_command():
    root = Tk()

    # Simulate a click on a button which closes the window with some delay
    async def button_pressed():
        await asyncio.sleep(0.1)
        root.destroy()

    event_loop = asyncio.new_event_loop()
    async_handler(button_pressed, event_loop=event_loop)()

    async_mainloop(root, event_loop)


@pytest.mark.timeout(TIMEOUT)
def test_async_event_handler():
    root = Tk()

    async def on_click(_event):
        await asyncio.sleep(0.1)
        root.destroy()

    event_loop = asyncio.new_event_loop()
    async_handler(on_click, event_loop=event_loop)(Mock("Event"))

    async_mainloop(root, event_loop)


@pytest.mark.timeout(TIMEOUT)
def test_async_command_as_decorator():
    root = Tk()

    # Simulate a click on a button which closes the window with some delay
    # @async_handler
    async def button_pressed():
        await asyncio.sleep(0.1)
        root.destroy()

    event_loop = asyncio.new_event_loop()
    button_pressed = async_handler(button_pressed, event_loop=event_loop)
    button_pressed()

    async_mainloop(root, event_loop)


@pytest.mark.timeout(TIMEOUT)
def test_async_event_handler_as_decorator():
    root = Tk()

    # @async_handler
    async def on_click(_event):
        await asyncio.sleep(0.1)
        root.destroy()

    event_loop = asyncio.new_event_loop()
    on_click = async_handler(on_click, event_loop=event_loop)
    on_click(Mock("Event"))

    async_mainloop(root, event_loop)


@pytest.mark.timeout(TIMEOUT)
def test_repeated_after_allows_asyncio_to_run():
    root = Tk()
    root.withdraw()
    event_loop = asyncio.new_event_loop()
    frames = 0
    frame_limit = 256
    frames_seen_by_asyncio = None

    def record_progress():
        nonlocal frames_seen_by_asyncio
        frames_seen_by_asyncio = frames

    def animate():
        nonlocal frames
        frames += 1
        if frames == 1:
            event_loop.call_soon(record_progress)
        if frames < frame_limit:
            root.after(0, animate)
        else:
            root.destroy()

    root.after(0, animate)
    try:
        async_mainloop(root, event_loop)
    finally:
        event_loop.close()

    assert frames == frame_limit
    assert frames_seen_by_asyncio is not None
    assert 0 < frames_seen_by_asyncio < frame_limit


@pytest.mark.timeout(TIMEOUT)
def test_two_delayed_timers_allow_asyncio_to_run():
    root = Tk()
    root.withdraw()
    event_loop = asyncio.new_event_loop()
    frame_limit = 256
    frames = 0
    frames_seen_by_asyncio = []
    timers = ["", ""]

    def animate(index):
        nonlocal frames
        frames += 1
        if frames == 1:
            event_loop.call_soon(lambda: frames_seen_by_asyncio.append(frames))
        if frames == frame_limit:
            root.after_cancel(timers[1 - index])
            root.destroy()
            return

        # The other timer becomes ready while this frame is being processed.
        time.sleep(0.002)
        timers[index] = root.after(1, animate, index)

    for index in range(len(timers)):
        timers[index] = root.after(1, animate, index)
    try:
        async_mainloop(root, event_loop)
    finally:
        event_loop.close()

    assert frames == frame_limit
    assert len(frames_seen_by_asyncio) == 1
    assert 0 < frames_seen_by_asyncio[0] < frame_limit
