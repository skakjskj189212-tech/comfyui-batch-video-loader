import os

SUPPORTED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}


def get_numbered_videos(folder_path):
    """Returns sorted list of (number, filename, full_path) for all numbered videos in folder."""
    results = []
    try:
        for f in os.listdir(folder_path):
            name, ext = os.path.splitext(f)
            if ext.lower() in SUPPORTED_EXTENSIONS and name.isdigit():
                full_path = os.path.join(folder_path, f)
                results.append((int(name), f, full_path))
    except Exception:
        pass
    results.sort(key=lambda x: x[0])
    return results


class BatchVideoLoader:
    """
    Loads a video from a numbered folder (1.mp4, 2.mp4, 3.mp4...).

    Two modes:
    - exact_number : load the file whose name matches the number (crashes if missing)
    - skip_missing : treat the number as a POSITION in existing files, skipping gaps
                     e.g. folder has 1.mp4, 3.mp4, 5.mp4
                          position 2 → loads 3.mp4 (skips missing 2.mp4)
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "folder_path": ("STRING", {"default": "", "multiline": False}),
                "video_number": (
                    "INT",
                    {"default": 1, "min": 1, "max": 9999, "step": 1},
                ),
                "mode": (
                    ["skip_missing", "exact_number"],
                    {"default": "skip_missing"},
                ),
            }
        }

    RETURN_TYPES = ("STRING", "STRING", "INT", "INT", "INT")
    RETURN_NAMES = ("video_path", "filename", "video_number", "position", "total_videos")
    FUNCTION = "load_video"
    CATEGORY = "Video/Batch"

    def load_video(self, folder_path, video_number, mode):
        print(
            f"[BatchVideoLoader] Mode={mode} | Requested={video_number} | Folder={folder_path}"
        )

        if not os.path.isdir(folder_path):
            raise FileNotFoundError(
                f"[BatchVideoLoader] Folder not found: {folder_path}"
            )

        videos = get_numbered_videos(folder_path)

        if not videos:
            raise FileNotFoundError(
                f"[BatchVideoLoader] No numbered videos found in: {folder_path}"
            )

        if mode == "exact_number":
            # Load exactly {video_number}.mp4 — crash if missing
            match = next(
                ((n, f, p) for n, f, p in videos if n == video_number), None
            )
            if match is None:
                available = ", ".join(f for _, f, _ in videos)
                raise FileNotFoundError(
                    f"[BatchVideoLoader] Video {video_number} not found.\n"
                    f"Available: {available}"
                )
            num, fname, path = match
            position = next(i + 1 for i, (n, _, _) in enumerate(videos) if n == num)
            total = len(videos)

        else:
            # skip_missing — treat video_number as a 1-based POSITION index
            total = len(videos)
            if video_number > total:
                available = ", ".join(f for _, f, _ in videos)
                raise IndexError(
                    f"[BatchVideoLoader] Position {video_number} requested but only {total} video(s) exist.\n"
                    f"Available: {available}"
                )
            num, fname, path = videos[video_number - 1]
            position = video_number

        print(f"[BatchVideoLoader] ✅ Loaded: {fname} (position {position}/{total})")
        return (path, fname, num, position, total)


class BatchVideoCounter:
    """
    Scans a folder for numbered videos and reports the count.
    Also warns about any gaps in the sequence.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "folder_path": ("STRING", {"default": "", "multiline": False}),
            }
        }

    RETURN_TYPES = ("INT", "STRING")
    RETURN_NAMES = ("total_count", "found_files_list")
    FUNCTION = "count_videos"
    CATEGORY = "Video/Batch"

    def count_videos(self, folder_path):
        print(f"[BatchVideoCounter] Scanning: {folder_path}")

        if not os.path.isdir(folder_path):
            return (0, f"Folder not found: {folder_path}")

        videos = get_numbered_videos(folder_path)
        count = len(videos)
        file_list_str = (
            "\n".join(f for _, f, _ in videos) if videos else "No numbered videos found."
        )

        # Detect and report gaps
        if videos:
            numbers = [n for n, _, _ in videos]
            expected = set(range(numbers[0], numbers[-1] + 1))
            missing = sorted(expected - set(numbers))
            if missing:
                file_list_str += (
                    f"\n\n⚠️ Missing numbers: {', '.join(str(m) for m in missing)}"
                )

        print(f"[BatchVideoCounter] Found {count} videos.")
        return (count, file_list_str)


# -----------------------------------------------------------------------
# Register nodes with ComfyUI
# -----------------------------------------------------------------------
NODE_CLASS_MAPPINGS = {
    "BatchVideoLoader": BatchVideoLoader,
    "BatchVideoCounter": BatchVideoCounter,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "BatchVideoLoader": "📂 Batch Video Loader",
    "BatchVideoCounter": "🔢 Batch Video Counter",
}
