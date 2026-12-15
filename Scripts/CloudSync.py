import shutil
import pathlib

def load(source_list, target_list):
    """
    Copies files from source_list to target_list.
    Both inputs should be arrays of strings or Path objects.
    """
    for src, dst in zip(source_list, target_list):
        src_path = pathlib.Path(src)
        dst_path = pathlib.Path(dst)

        if src_path.exists():
            try:
                # Ensure the destination folder exists
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                
                # copy2 replaces the file and keeps metadata
                shutil.copy2(src_path, dst_path)
                print(f" Synced: {src_path.name} -> {dst_path.parent.name}")
            except Exception as e:
                print(f" Failed to sync {src_path.name}: {e}")
        else:
            print(f" Source missing: {src_path}")