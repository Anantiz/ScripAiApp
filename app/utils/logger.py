import os
import atexit
import threading
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, Union, TextIO, Dict
from collections import OrderedDict # Used for LRU cache mechanism
from dotenv import load_dotenv, find_dotenv

from utils.colors import RED, HIGH_RED, WHITE, HIGH_WHITE, BLUE, HIGH_BLUE, GREEN, HIGH_GREEN, CYAN, HIGH_CYAN, MAGENTA, HIGH_MAGENTA, RESET



load_dotenv(find_dotenv())  # Load environment variables from .env file
DEBUG_ENVIRONMENT:bool = bool(os.getenv("DEBUG_ENVIRONMENT", "False").lower().strip() in ("true", "1", "yes", "debug", "on"))
DUMP_LOGS_DIR: str = os.getenv("DUMP_LOGS_DIR", "logs/dump/").rstrip("/")
print(f"DEBUG_ENVIRONMENT: {DEBUG_ENVIRONMENT}, DUMP_LOGS_DIR: {DUMP_LOGS_DIR}", file=sys.stderr)

# --- Your environment variable setup remains the same ---
LOG_FILE_LLM = os.getenv("LOG_FILE_LLM", "logs/llm.log")
LOG_FILE_ERRORS = os.getenv("LOG_FILE_ERRORS", "logs/errors.log")
LOG_FILE_DEBUG = os.getenv("LOG_FILE_DEBUG", "logs/debug.log")
# ---

class Logger:
    # --- Class-Level Shared State ---
    _handle_cache: OrderedDict[Path, TextIO] = OrderedDict()
    _cache_lock = threading.Lock()
    _max_cache_size: int = 20  # Max number of open files
    _loggers_config: Dict[Path, Dict] = {} # Store config per path if needed (e.g., max_size)
    _atexit_registered = False # Ensure atexit is registered only once

    _terminal_colors = {
        "ERROR": (HIGH_RED, RED),
        "WARN" : (HIGH_WHITE, WHITE),
        "DEBUG": (RESET, RESET),
        "INFO" : (HIGH_BLUE, BLUE),
        "INFO2" : (HIGH_GREEN, GREEN),
        "INFO3" : (HIGH_CYAN, CYAN),
        "INFO_API" : (HIGH_MAGENTA, MAGENTA),
    }


    def __init__(
        self,
        logfile: Union[str, Path],
        mode: str = "a", # Usually 'a', rotation uses 'w' internally temporarily
        encoding: str = "utf-8",
        timestamp_format: str = "%Y-%m-%d %H:%M:%S",
        max_file_size: Optional[int] = None,  # in bytes
        backup_count: int = 3,
    ):
        """
        Initialize a logger instance configuration.
        Doesn't open the file here, manages configuration.

        Args:
            logfile: Path to the log file (str or Path object)
            mode: File opening mode ('a' for append typically)
            encoding: File encoding
            timestamp_format: Format for timestamps in logs
            max_file_size: Maximum file size before rotation (None for no rotation)
            backup_count: Number of backup files to keep when rotating
        """
        self.logfile = Path(logfile).resolve() # Use absolute path as key
        self.mode = mode
        self.encoding = encoding
        self.timestamp_format = timestamp_format

        # Store config associated with this path (overwrites if re-declared)
        # Use lock to prevent race conditions during config update
        with Logger._cache_lock:
            Logger._loggers_config[self.logfile] = {
                "max_file_size": max_file_size,
                "backup_count": backup_count,
                "encoding": encoding,
                "mode": mode, # Base mode
            }
            # Ensure atexit handler is registered
            if not Logger._atexit_registered:
                atexit.register(Logger._close_all_cached_handles)
                Logger._atexit_registered = True

        # Ensure directory exists early (doesn't need lock)
        try:
            self.logfile.parent.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            print(f"WARNING: Could not create log directory {self.logfile.parent}: {e}", file=sys.stderr)

    @classmethod
    def _get_handle(cls, logfile_path: Path) -> Optional[TextIO]:
        """
        Gets the file handle from the cache or opens a new one.
        Manages LRU eviction. MUST be called with _cache_lock held.
        """
        # 1. Check if handle exists and is open
        if logfile_path in cls._handle_cache:
            handle = cls._handle_cache[logfile_path]
            if not handle.closed:
                cls._handle_cache.move_to_end(logfile_path) # Mark as recently used
                return handle
            else:
                del cls._handle_cache[logfile_path]

        # 2. Handle doesn't exist or was closed, need to open
        if len(cls._handle_cache) >= cls._max_cache_size:
            lru_path, lru_handle = cls._handle_cache.popitem(last=False) # pop(first_item)
            try:
                if not lru_handle.closed:
                    lru_handle.flush()
                    lru_handle.close()
            except IOError as e:
                import sys
                print(f"ERROR: Failed to close evicted handle {lru_path}: {e}", file=sys.stderr)

        # 3. Open the new file
        try:
            # Ensure directory exists again (might be needed if cache was cleared)
            logfile_path.parent.mkdir(parents=True, exist_ok=True)

            # Get config for this path
            config = cls._loggers_config.get(logfile_path, {})
            encoding = config.get("encoding", "utf-8")
            mode = config.get("mode", "a") # Use base mode 'a' usually

            # *** Rotation check BEFORE opening (only matters if file exists) ***
            # Note: This adds overhead but ensures we don't open a file just to rotate it.
            # A simpler approach might be to open append, check size, then rotate if needed.
            cls._check_and_rotate_if_needed(logfile_path, None) # Check before opening

            # Open the file
            new_handle = open(logfile_path, mode, encoding=encoding)
            cls._handle_cache[logfile_path] = new_handle
            cls._handle_cache.move_to_end(logfile_path) # Mark as recently used
            # print(f"Opened and cached handle for: {logfile_path}") # Debug
            return new_handle
        except (IOError, OSError) as e:
            import sys
            print(f"CRITICAL: Failed to open log file {logfile_path}: {e}", file=sys.stderr)
            return None # Failed to get handle

    @classmethod
    def _close_handle_in_cache(cls, logfile_path: Path, handle: Optional[TextIO] = None):
        """Closes and removes a specific handle from the cache. Needs lock held."""
        # print(f"Attempting to close handle in cache for: {logfile_path}") # Debug
        path_to_remove = logfile_path.resolve() # Ensure consistent key

        # Prioritize closing the passed handle if provided and still matches cache
        actual_handle_to_close = None
        if handle and not handle.closed and cls._handle_cache.get(path_to_remove) is handle:
            actual_handle_to_close = handle
        elif path_to_remove in cls._handle_cache:
            actual_handle_to_close = cls._handle_cache[path_to_remove]

        # Remove from cache first
        if path_to_remove in cls._handle_cache:
            del cls._handle_cache[path_to_remove]

        # Close the handle
        if actual_handle_to_close and not actual_handle_to_close.closed:
            try:
                actual_handle_to_close.flush()
                actual_handle_to_close.close()
                # print(f"Closed handle from cache for: {logfile_path}") # Debug
            except IOError as e:
                import sys
                print(f"ERROR: Failed to close cached handle {logfile_path}: {e}", file=sys.stderr)

    @classmethod
    def _check_and_rotate_if_needed(cls, logfile_path: Path, current_handle: Optional[TextIO]):
        """Checks size and performs rotation if needed. Needs lock held."""
        config = cls._loggers_config.get(logfile_path)
        if not config or not config.get("max_file_size"):
            return # No rotation configured for this file

        max_size = config["max_file_size"]
        needs_rotation = False

        try:
            # Check size. If handle is open, use fstat for efficiency. Otherwise, use Path.stat.
            current_size = -1
            if current_handle and not current_handle.closed:
                # Flush before checking size via fileno to be accurate
                current_handle.flush()
                current_size = os.fstat(current_handle.fileno()).st_size
            elif logfile_path.exists():
                current_size = logfile_path.stat().st_size

            if current_size != -1 and current_size > max_size:
                needs_rotation = True
                # print(f"Rotation needed for {logfile_path}. Size: {current_size} > {max_size}") # Debug

        except (OSError, IOError) as e:
            import sys
            print(f"WARNING: Could not check log file size for {logfile_path}: {e}", file=sys.stderr)
            return # Don't rotate if size check fails

        if needs_rotation:
            # Close the handle *before* renaming files
            cls._close_handle_in_cache(logfile_path, current_handle)

            # Perform file renaming
            backup_count = config.get("backup_count", 3)

            # print(f"Performing rotation for: {logfile_path}") # Debug
            try:
                # Rename existing backups (log.log.1 -> log.log.2, etc.)
                # Iterate downwards to avoid overwriting
                for i in range(backup_count - 1, 0, -1):
                    src = logfile_path.with_suffix(f"{logfile_path.suffix}.{i}")
                    dst = logfile_path.with_suffix(f"{logfile_path.suffix}.{i+1}")
                    if src.exists():
                        if dst.exists():
                            dst.unlink()
                        src.rename(dst)

                # Rename current log file to backup '.1'
                if logfile_path.exists():
                    dst1 = logfile_path.with_suffix(f"{logfile_path.suffix}.1")
                    if dst1.exists():
                        dst1.unlink()
                    logfile_path.rename(dst1)
                    # print(f"Rotated {logfile_path} to {dst1}") # Debug

            except OSError as e:
                import sys
                print(f"ERROR: Log rotation failed for {logfile_path}: {e}", file=sys.stderr)
                # Rotation failed, state might be inconsistent.
                # The old file might still exist or be partially renamed.
                # The handle is closed. Next log attempt will try to open (potentially the old file again).

    @classmethod
    def _close_all_cached_handles(cls):
        """Closes all handles in the cache. Called by atexit."""
        # print("atexit: Closing all cached logger handles...") # Debug
        with cls._cache_lock:
            paths_to_close = list(cls._handle_cache.keys()) # Copy keys
            for path in paths_to_close:
                if path in cls._handle_cache: # Check again after potential modifications
                    handle = cls._handle_cache.pop(path)
                    if handle and not handle.closed:
                        try:
                            # print(f"atexit: Closing handle for {path}") # Debug
                            handle.flush()
                            handle.close()
                        except IOError as e:
                            import sys
                            print(f"atexit: Error closing handle {path}: {e}", file=sys.stderr)
            cls._handle_cache.clear() # Ensure cache is empty

    # --- Instance Methods ---

    def __enter__(self):
        """Context manager entry - ensures handle is available in cache."""
        with Logger._cache_lock:
            # Getting the handle ensures it's opened if needed and marked as recently used
            handle = Logger._get_handle(self.logfile)
            if not handle:
                # Log or raise if handle couldn't be obtained
                print(f"ERROR: Could not obtain log handle for {self.logfile} in __enter__", file=sys.stderr)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - Does NOT close the shared handle."""
        # The handle remains open in the cache for efficiency.
        # Cleanup is handled by LRU eviction or atexit.

    def _get_timestamp(self) -> str:
        """Get current timestamp string"""
        return datetime.now().strftime(self.timestamp_format)

    def log(self, message: str, level: str = "INFO", include_timestamp: bool = True, job_id: int = 0):
        """
        Log a message using the shared cache and rotation logic.

        Args:
            message: The message to log
            level: Log level (e.g., "INFO", "ERROR")
            include_timestamp: Whether to prepend a timestamp
            job_id: To filter logs by job ID, if needed
        """
        handle = None
        try:
            with Logger._cache_lock:
                # 1. Get handle (opens/retrieves/evicts)
                handle = Logger._get_handle(self.logfile)
                if not handle or handle.closed:
                    # Already logged error in _get_handle if opening failed
                    return # Cannot log if handle is invalid

                # 2. Check rotation BEFORE writing
                # Pass the current handle for efficient size check
                Logger._check_and_rotate_if_needed(self.logfile, handle)

                # 3. If rotation occurred, handle was closed. Get the new one.
                # Re-check if the handle we have is still the one in cache and open
                current_cached_handle = Logger._handle_cache.get(self.logfile)
                if not handle or handle.closed or handle is not current_cached_handle:
                    handle = Logger._get_handle(self.logfile) # Get the potentially new handle
                    if not handle or handle.closed:
                        # Logged error in _get_handle
                        return # Cannot log

                # 4. Format and Write
                log_entry_parts = []
                if include_timestamp:
                    log_entry_parts.append(f"[{self._get_timestamp()}]")
                if job_id:
                    log_entry_parts.append(f"[Job {job_id}]")
                if level:
                    log_entry_parts.append(f"[{level}]")
                log_entry_parts.append(message.strip())
                log_entry = " ".join(log_entry_parts) + "\n"

                handle.write(log_entry)
                handle.flush() # Ensure written to OS buffer

        except Exception as e:
            # Catch unexpected errors during logging
            import sys
            print(f"UNEXPECTED LOGGING ERROR for {self.logfile}: {e}", file=sys.stderr)
            # Avoid trying to close handle here, let cache manage it
            # If the error was during write/flush, the handle might be bad.
            # The next call to _get_handle might detect and remove it.

    def log_separator(self, char: str = "-", length: int = 80):
        return
        self.log(char * length, level="", include_timestamp=False)

    def log_header(self, header: str, char: str = "="):
        sep = char * 80
        self.log(sep, level="INFO", include_timestamp=False)
        self.log(header.upper(), level="INFO", include_timestamp=False)
        self.log(sep, level="INFO", include_timestamp=False)

    @classmethod
    def tlog(cls, message: str, level: str = "DEBUG", include_timestamp: bool = True, also_write_to_file: bool = True, job_id:int = 0):
        """
        Terminal log for quick messages, uses colors based on level.
        """
        if level not in cls._terminal_colors:
            print(f"WARNING: Unknown log level '{level}' for tlog, using 'DEBUG' color.", file=sys.stderr)
            level = "DEBUG"

        print(f"{cls._terminal_colors[level][0]}[{level}]{cls._terminal_colors[level][1]} {message.strip()}{RESET}", file=sys.stderr)

        if also_write_to_file:
            logger = cls(logfile=LOG_FILE_DEBUG)
            logger.log(message, level=level, include_timestamp=include_timestamp, job_id=job_id)

    @classmethod
    def debug(cls, message: str, also_write_to_file: bool = True, job_id:int=0):
        """ For logging details of the code execution, not for user errors """
        cls.tlog(f"{message}", level="DEBUG", also_write_to_file=also_write_to_file, job_id=job_id)

    @classmethod
    def info(cls, message: str, also_write_to_file: bool = True, job_id:int=0):
        """ Default log level to inform about normal operations """
        cls.tlog(f"{message}", level="INFO", also_write_to_file=also_write_to_file, job_id=job_id)

    @classmethod
    def info2(cls, message: str, also_write_to_file: bool = True, job_id:int=0):
        """ Info2 is for note worthy info """
        cls.tlog(f"{message}", level="INFO2", also_write_to_file=also_write_to_file, job_id=job_id)

    @classmethod
    def info3(cls, message: str, also_write_to_file: bool = True, job_id:int=0):
        """ Info3 is for even more important info """
        cls.tlog(f"{message}", level="INFO3", also_write_to_file=also_write_to_file, job_id=job_id)

    @classmethod
    def info_api(cls, message: str, also_write_to_file: bool = True, job_id:int=0):
        """ Info2 is for API specific messages """
        cls.tlog(f"{message}", level="INFO_API", also_write_to_file=also_write_to_file, job_id=job_id)

    @classmethod
    def warning(cls, message: str, also_write_to_file: bool = True, job_id:int=0):
        """
        Something went wrong but was handled as per design.
        It most likely doesn't need a fix.
        """
        cls.tlog(f"{message}", level="WARN", also_write_to_file=also_write_to_file, job_id=job_id)

    @classmethod
    def error(cls, message: str, also_write_to_file: bool = True, job_id:int=0):
        """ For logging Critical Errors that should be fixed ASAP """
        cls.tlog(f"{message}", level="ERROR", also_write_to_file=also_write_to_file, job_id=job_id)

    # --- Class method to change cache size ---
    @classmethod
    def set_max_open_files(cls, size: int):
        if size > 0:
            with cls._cache_lock:
                cls._max_cache_size = size
                # Optional: Evict excess handles immediately if size is reduced
                while len(cls._handle_cache) > cls._max_cache_size:
                    lru_path, lru_handle = cls._handle_cache.popitem(last=False)
                    # print(f"Cache resized. Evicting LRU: {lru_path}") # Debug
                    try:
                        if not lru_handle.closed:
                            lru_handle.flush()
                            lru_handle.close()
                    except IOError as e:
                        import sys
                        print(f"ERROR: Failed to close evicted handle {lru_path} during resize: {e}", file=sys.stderr)
