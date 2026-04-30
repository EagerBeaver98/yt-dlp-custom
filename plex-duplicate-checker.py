import os
import sys
import threading
import time
from pathlib import Path
from collections import defaultdict


def find_duplicates(root_path):
    """
    Find duplicate filenames in the given directory and all subdirectories,
    ignoring file extensions.
    Returns a dictionary where keys are filenames (without extension) and values are lists of full paths.
    """
    file_dict = defaultdict(list)
    
    # Walk through all directories and subdirectories
    for dirpath, dirnames, filenames in os.walk(root_path):
        for filename in filenames:
            full_path = os.path.join(dirpath, filename)
            # Get filename without extension
            name_without_ext = os.path.splitext(filename)[0]
            file_dict[name_without_ext].append(full_path)
    
    # Filter to only keep duplicates (files with more than one occurrence)
    duplicates = {name: paths for name, paths in file_dict.items() if len(paths) > 1}
    
    return duplicates


def delete_files(file_paths, keep_index):
    """
    Delete all files except the one at keep_index.
    """
    for i, path in enumerate(file_paths):
        if i != keep_index:
            try:
                os.remove(path)
            except Exception as e:
                print(f"Error deleting {path}: {e}")
                return False
    return True


def show_loading_spinner(stop_event):
    """
    Display a loading spinner in the console.
    Runs in a separate thread and stops when stop_event is set.
    """
    spinner_chars = ['|', '/', '-', '\\']
    i = 0
    while not stop_event.is_set():
        print(f"\rFinding duplicates... {spinner_chars[i % len(spinner_chars)]}", end="", flush=True)
        i += 1
        time.sleep(0.1)
    
    # Clear the spinner line
    print("\r" + " " * 30 + "\r", end="", flush=True)


def main():
    # Get the folder path from command line argument
    if len(sys.argv) < 2:
        print("Usage: python duplicate_finder.py <folder_path>")
        sys.exit(1)
    
    folder_path = sys.argv[1]
    
    # Validate the path exists
    if not os.path.exists(folder_path):
        print(f"Error: The path '{folder_path}' does not exist.")
        sys.exit(1)
    
    if not os.path.isdir(folder_path):
        print(f"Error: The path '{folder_path}' is not a directory.")
        sys.exit(1)
    
    # Find duplicates
    stop_spinner = threading.Event()
    spinner_thread = threading.Thread(target=show_loading_spinner, args=(stop_spinner,), daemon=True)
    spinner_thread.start()
    
    duplicates = find_duplicates(folder_path)
    
    stop_spinner.set()
    spinner_thread.join(timeout=0.5)
    
    # If no duplicates, exit silently
    if not duplicates:
        return
    
    # Process each set of duplicates
    for filename, paths in duplicates.items():
        print(f"\nDuplicate files found for: {filename}")
        
        # Display the list of duplicate files
        for i, path in enumerate(paths, start=1):
            print(f"{i}. {path}")
        
        # Prompt user to select which file to keep
        while True:
            try:
                choice = input("Which file would you like to keep? (or 'x' to skip)\n")
                
                # Check if user wants to skip this duplicate
                if choice.lower() == 'x':
                    print("Skipping this duplicate\n")
                    break
                
                choice_num = int(choice)
                
                if 1 <= choice_num <= len(paths):
                    # Delete all files except the chosen one
                    if delete_files(paths, choice_num - 1):
                        print("Successfully deleted duplicate files\n")
                    break
                else:
                    print(f"Please enter a number between 1 and {len(paths)}")
            except ValueError:
                print("Please enter a valid number or 'x' to skip")
            except KeyboardInterrupt:
                print("\nOperation cancelled by user")
                sys.exit(0)


if __name__ == "__main__":
    main()
