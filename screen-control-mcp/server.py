"""
Screen Control MCP Server
==========================
A Model Context Protocol server that provides mouse, keyboard, and screenshot
tools for AI-driven computer control via VS Code Copilot.

Loop: screenshot → analyze → act → screenshot → repeat
"""

import os
import tempfile
import time
from pathlib import Path

import mss
import mss.tools
import pyautogui
from mcp.server.fastmcp import FastMCP

# --- Configuration ---
mcp = FastMCP("screen-control")

SCREENSHOT_DIR = os.path.join(tempfile.gettempdir(), "screen-control-mcp")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

# PyAutoGUI settings
pyautogui.FAILSAFE = True   # Move mouse to top-left corner to abort
pyautogui.PAUSE = 0.1       # Small pause between actions for stability


# =============================================================================
# Screenshot Tools
# =============================================================================

@mcp.tool()
def screenshot(monitor: int = 0) -> str:
    """Take a screenshot of the screen.

    Returns the file path of the saved screenshot.
    Use view_image with the returned path to analyze, then call delete_screenshot.

    Args:
        monitor: Monitor number (0 = all monitors combined, 1 = first, 2 = second, etc.)
    """
    with mss.mss() as sct:
        filename = f"screenshot_{int(time.time() * 1000)}.png"
        filepath = os.path.join(SCREENSHOT_DIR, filename)
        monitor_info = sct.monitors[monitor]
        img = sct.grab(monitor_info)
        mss.tools.to_png(img.rgb, img.size, output=filepath)
    return filepath


@mcp.tool()
def screenshot_region(left: int, top: int, width: int, height: int) -> str:
    """Take a screenshot of a specific region of the screen.

    Args:
        left: X coordinate of the top-left corner.
        top: Y coordinate of the top-left corner.
        width: Width of the region in pixels.
        height: Height of the region in pixels.
    """
    with mss.mss() as sct:
        region = {"left": left, "top": top, "width": width, "height": height}
        filename = f"screenshot_{int(time.time() * 1000)}.png"
        filepath = os.path.join(SCREENSHOT_DIR, filename)
        img = sct.grab(region)
        mss.tools.to_png(img.rgb, img.size, output=filepath)
    return filepath


@mcp.tool()
def delete_screenshot(filepath: str) -> str:
    """Delete a screenshot file after it has been analyzed.

    Args:
        filepath: The full path to the screenshot file to delete.
    """
    abs_path = os.path.abspath(filepath)
    safe_dir = os.path.abspath(SCREENSHOT_DIR)
    if not abs_path.startswith(safe_dir + os.sep) and abs_path != safe_dir:
        return "Error: Can only delete files from the screenshot temp directory."
    if os.path.exists(abs_path):
        os.remove(abs_path)
        return f"Deleted: {abs_path}"
    return f"File not found: {abs_path}"


@mcp.tool()
def cleanup_all_screenshots() -> str:
    """Delete all screenshot files in the temp directory."""
    count = 0
    for f in Path(SCREENSHOT_DIR).glob("screenshot_*.png"):
        f.unlink()
        count += 1
    return f"Deleted {count} screenshot(s) from {SCREENSHOT_DIR}"


# =============================================================================
# Screen Info
# =============================================================================

@mcp.tool()
def get_screen_size() -> str:
    """Get the screen dimensions and current mouse position."""
    size = pyautogui.size()
    pos = pyautogui.position()
    return f"Screen: {size.width}x{size.height} | Mouse at: ({pos.x}, {pos.y})"


@mcp.tool()
def get_mouse_position() -> str:
    """Get the current mouse cursor position."""
    pos = pyautogui.position()
    return f"({pos.x}, {pos.y})"


# =============================================================================
# Mouse Tools
# =============================================================================

@mcp.tool()
def mouse_click(x: int, y: int, button: str = "left", clicks: int = 1) -> str:
    """Click the mouse at the specified screen coordinates.

    Args:
        x: X coordinate (pixels from left edge).
        y: Y coordinate (pixels from top edge).
        button: 'left', 'right', or 'middle'.
        clicks: Number of clicks (1=single, 2=double, 3=triple).
    """
    pyautogui.click(x=x, y=y, button=button, clicks=clicks)
    return f"Clicked {button} {clicks}x at ({x}, {y})"


@mcp.tool()
def mouse_move(x: int, y: int, duration: float = 0.2) -> str:
    """Move the mouse cursor to the specified coordinates.

    Args:
        x: Target X coordinate.
        y: Target Y coordinate.
        duration: Seconds for the move animation (0 = instant).
    """
    pyautogui.moveTo(x=x, y=y, duration=duration)
    return f"Moved to ({x}, {y})"


@mcp.tool()
def mouse_drag(
    start_x: int, start_y: int, end_x: int, end_y: int,
    duration: float = 0.5, button: str = "left"
) -> str:
    """Drag the mouse from one position to another.

    Args:
        start_x: Starting X coordinate.
        start_y: Starting Y coordinate.
        end_x: Ending X coordinate.
        end_y: Ending Y coordinate.
        duration: Seconds for the drag motion.
        button: Mouse button to hold ('left', 'right', 'middle').
    """
    pyautogui.moveTo(start_x, start_y, duration=0.1)
    pyautogui.drag(
        end_x - start_x, end_y - start_y,
        duration=duration, button=button
    )
    return f"Dragged from ({start_x}, {start_y}) to ({end_x}, {end_y})"


@mcp.tool()
def mouse_scroll(clicks: int, x: int = -1, y: int = -1) -> str:
    """Scroll the mouse wheel.

    Args:
        clicks: Scroll amount. Positive = up, negative = down.
        x: X coordinate to scroll at (-1 = current position).
        y: Y coordinate to scroll at (-1 = current position).
    """
    kw = {}
    if x >= 0 and y >= 0:
        kw = {"x": x, "y": y}
    pyautogui.scroll(clicks, **kw)
    direction = "up" if clicks > 0 else "down"
    return f"Scrolled {direction} {abs(clicks)} clicks"


# =============================================================================
# Keyboard Tools
# =============================================================================

@mcp.tool()
def keyboard_type(text: str, interval: float = 0.02) -> str:
    """Type text character by character. Works with ASCII characters.
    For special characters or Unicode, use keyboard_paste instead.

    Args:
        text: The text string to type.
        interval: Seconds between each keystroke.
    """
    pyautogui.typewrite(text, interval=interval)
    preview = text[:80] + ("..." if len(text) > 80 else "")
    return f"Typed: {preview}"


@mcp.tool()
def keyboard_paste(text: str) -> str:
    """Paste text via the clipboard. Works with any characters including Unicode.

    Args:
        text: The text to paste.
    """
    import pyperclip
    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "v")
    preview = text[:80] + ("..." if len(text) > 80 else "")
    return f"Pasted: {preview}"


@mcp.tool()
def keyboard_hotkey(keys: str) -> str:
    """Press a keyboard shortcut (hotkey combination).

    Args:
        keys: Keys joined by '+' (e.g., 'ctrl+c', 'alt+tab', 'ctrl+shift+s',
              'win+d'). Supported modifiers: ctrl, alt, shift, win/winleft/winright.
    """
    key_list = [k.strip().lower() for k in keys.split("+")]
    pyautogui.hotkey(*key_list)
    return f"Pressed: {keys}"


@mcp.tool()
def keyboard_press(key: str, presses: int = 1) -> str:
    """Press a single key one or more times.

    Args:
        key: The key name (e.g., 'enter', 'tab', 'escape', 'space', 'backspace',
             'delete', 'up', 'down', 'left', 'right', 'f1'-'f12', 'a'-'z', '0'-'9').
        presses: Number of times to press.
    """
    pyautogui.press(key, presses=presses)
    return f"Pressed '{key}' x{presses}"


# =============================================================================
# Window Tools
# =============================================================================

@mcp.tool()
def locate_on_screen(image_path: str, confidence: float = 0.8) -> str:
    """Find an image/icon on screen and return its center coordinates.
    Requires opencv-python to be installed for confidence matching.

    Args:
        image_path: Path to the image file to find on screen.
        confidence: Match confidence threshold (0.0 to 1.0). Lower = more lenient.
    """
    try:
        location = pyautogui.locateOnScreen(image_path, confidence=confidence)
        if location:
            center = pyautogui.center(location)
            return f"Found at center: ({center.x}, {center.y}) | Region: {location}"
        return "Image not found on screen."
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def wait_and_click_image(
    image_path: str, timeout: int = 10, confidence: float = 0.8
) -> str:
    """Wait for an image to appear on screen, then click its center.

    Args:
        image_path: Path to the image file to find and click.
        timeout: Maximum seconds to wait for the image.
        confidence: Match confidence threshold (0.0 to 1.0).
    """
    start = time.time()
    while time.time() - start < timeout:
        try:
            location = pyautogui.locateOnScreen(image_path, confidence=confidence)
            if location:
                center = pyautogui.center(location)
                pyautogui.click(center.x, center.y)
                return f"Found and clicked at ({center.x}, {center.y})"
        except pyautogui.ImageNotFoundException:
            pass
        time.sleep(0.5)
    return f"Image not found within {timeout}s timeout."


# =============================================================================
# Entry Point
# =============================================================================

if __name__ == "__main__":
    mcp.run(transport="stdio")
