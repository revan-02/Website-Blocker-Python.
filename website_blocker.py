import tkinter as tk
from tkinter import messagebox, simpledialog
import getpass
import platform
import os
import subprocess
from datetime import datetime, timedelta
import threading
import time

# -----------------------------
# Configuration / Globals
# -----------------------------
redirect = "127.0.0.1"

if platform.system() == "Windows":
    hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
else:
    hosts_path = "/etc/hosts"

current_user = getpass.getuser()
user_file = f"blocked_sites_{current_user}.txt"
log_file = f"blocked_log_{current_user}.txt"

APP_PASSWORD = "admin123"  # Change to your desired password

scheduled_blocks = []
temporary_blocks = []

font_name = "Roboto"  # Modern professional font
placeholder_text = "Enter websites separated by commas..."

# -----------------------------
# Helper Functions
# -----------------------------
def check_password():
    pwd = simpledialog.askstring("Password", "Enter Password:", show="*")
    if pwd != APP_PASSWORD:
        messagebox.showerror("Access Denied", "Incorrect password!")
        root.destroy()

def load_blocked_sites():
    listbox.delete(0, tk.END)
    try:
        with open(hosts_path, 'r') as file:
            for line in file:
                line = line.strip()
                if line.startswith(redirect):
                    parts = line.split()
                    if len(parts) > 1:
                        site = parts[1]
                        listbox.insert(tk.END, site)
        count = listbox.size()
        count_label.config(text=f"{count} site{'s' if count != 1 else ''} blocked")
    except PermissionError:
        messagebox.showerror("Permission Denied", "Run as Administrator to view blocked sites.")

def log_action(action, sites):
    try:
        with open(log_file, "a") as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {action}: {', '.join(sites)}\n")
    except:
        pass

def flush_dns():
    try:
        if platform.system() == "Windows":
            subprocess.run("ipconfig /flushdns", shell=True)
        elif platform.system() == "Darwin":
            subprocess.run("sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder", shell=True)
        else:
            subprocess.run("sudo systemd-resolve --flush-caches", shell=True)
        messagebox.showinfo("DNS Flushed", "DNS cache has been flushed.")
    except:
        messagebox.showwarning("Failed", "Could not flush DNS. Run script with proper permissions.")

def write_to_hosts(sites_to_block):
    try:
        with open(hosts_path, 'r+') as file:
            content = file.read()
            for s in sites_to_block:
                if s not in content:
                    file.write(f"\n{redirect} {s}")
    except PermissionError:
        messagebox.showerror("Permission Denied", "Run as Administrator to modify hosts file.")

def remove_from_hosts(sites_to_unblock):
    try:
        with open(hosts_path, 'r+') as file:
            lines = file.readlines()
            file.seek(0)
            for line in lines:
                if all(s not in line for s in sites_to_unblock):
                    file.write(line)
            file.truncate()
    except PermissionError:
        messagebox.showerror("Permission Denied", "Run as Administrator to modify hosts file.")

# -----------------------------
# Main Functionalities
# -----------------------------
def block_website():
    input_sites = entry.get().strip()
    if input_sites and input_sites != placeholder_text:
        sites = [s.strip().replace("www.", "") for s in input_sites.split(",")]
        sites_to_block = []
        for s in sites:
            sites_to_block.extend([s, "www." + s])
        write_to_hosts(sites_to_block)
        log_action("Blocked", sites_to_block)
        with open(user_file, "a") as f:
            for s in sites_to_block:
                f.write(s + "\n")
        load_blocked_sites()
        messagebox.showinfo("Blocked", f"{', '.join(sites_to_block)} blocked successfully.")
    else:
        messagebox.showerror("Error", "Please enter at least one website URL")

def unblock_website(site=None):
    if site is None:
        input_sites = entry.get().strip()
        if not input_sites or input_sites == placeholder_text:
            messagebox.showerror("Error", "Please enter a website URL")
            return
        sites = [s.strip().replace("www.", "") for s in input_sites.split(",")]
    else:
        sites = [site.replace("www.", "")]
    sites_to_unblock = []
    for s in sites:
        sites_to_unblock.extend([s, "www." + s])
    remove_from_hosts(sites_to_unblock)
    log_action("Unblocked", sites_to_unblock)
    if os.path.exists(user_file):
        with open(user_file, 'r') as f:
            lines = f.readlines()
        with open(user_file, 'w') as f:
            for line in lines:
                if all(s not in line for s in sites_to_unblock):
                    f.write(line)
    load_blocked_sites()
    messagebox.showinfo("Unblocked", f"{', '.join(sites_to_unblock)} unblocked successfully.")

def listbox_double_click(event):
    selection = listbox.curselection()
    if selection:
        site = listbox.get(selection[0])
        unblock_website(site)

# -----------------------------
# Scheduled / Temporary Blocks
# -----------------------------
def schedule_block():
    input_sites = entry.get().strip()
    if not input_sites or input_sites == placeholder_text:
        messagebox.showerror("Error", "Enter at least one website to schedule")
        return
    start_time_str = simpledialog.askstring("Schedule Start", "Enter start time (HH:MM, 24hr)")
    end_time_str = simpledialog.askstring("Schedule End", "Enter end time (HH:MM, 24hr)")
    if not start_time_str or not end_time_str:
        return
    try:
        start_time = datetime.strptime(start_time_str, "%H:%M").time()
        end_time = datetime.strptime(end_time_str, "%H:%M").time()
        sites = [s.strip().replace("www.", "") for s in input_sites.split(",")]
        scheduled_blocks.append((sites, start_time, end_time))
        messagebox.showinfo("Scheduled", f"Scheduled block for {', '.join(sites)} from {start_time_str} to {end_time_str}")
    except:
        messagebox.showerror("Error", "Invalid time format. Use HH:MM 24hr format")

def temporary_block():
    input_sites = entry.get().strip()
    if not input_sites or input_sites == placeholder_text:
        messagebox.showerror("Error", "Enter at least one website for temporary block")
        return
    duration_str = simpledialog.askstring("Temporary Block", "Enter duration in minutes")
    try:
        duration = int(duration_str)
        sites = [s.strip().replace("www.", "") for s in input_sites.split(",")]
        end_time = datetime.now() + timedelta(minutes=duration)
        temporary_blocks.append((sites, end_time))
        write_to_hosts([s for site in sites for s in (site, "www." + site)])
        log_action("Temporary Block", [s for site in sites for s in (site, "www." + site)])
        messagebox.showinfo("Temporary Block", f"Blocked {', '.join(sites)} for {duration} minutes")
        load_blocked_sites()
    except:
        messagebox.showerror("Error", "Invalid duration")

def background_scheduler():
    while True:
        now = datetime.now().time()
        for sites, start, end in scheduled_blocks:
            if start <= now <= end:
                write_to_hosts([s for site in sites for s in (site, "www." + site)])
            else:
                remove_from_hosts([s for site in sites for s in (site, "www." + site)])
        for tb in temporary_blocks[:]:
            sites, end_time = tb
            if datetime.now() >= end_time:
                remove_from_hosts([s for site in sites for s in (site, "www." + site)])
                temporary_blocks.remove(tb)
        time.sleep(30)

# -----------------------------
# GUI Setup
# -----------------------------
root = tk.Tk()
root.title("Professional Website Blocker")
root.geometry("900x700")
root.resizable(False, False)
root.configure(bg="#1A1D23")  # Modern dark background

check_password()

# Main container with proper padding
main_container = tk.Frame(root, bg="#1A1D23")
main_container.pack(fill=tk.BOTH, expand=True, padx=30, pady=25)

# ==================== HEADER SECTION ====================
header_frame = tk.Frame(main_container, bg="#1A1D23")
header_frame.pack(fill=tk.X, pady=(0, 25))

# Title with icon
title_container = tk.Frame(header_frame, bg="#1A1D23")
title_container.pack()

title_label = tk.Label(title_container, text="🛡️ Website Blocker Pro", 
                      font=(font_name, 26, "bold"), 
                      bg="#1A1D23", fg="#FFFFFF")
title_label.pack()

user_label = tk.Label(header_frame, text=f"Active User: {current_user}", 
                     font=(font_name, 12), 
                     bg="#1A1D23", fg="#8B949E")
user_label.pack(pady=(8, 0))

# Elegant separator
separator = tk.Frame(main_container, height=2, bg="#30363D")
separator.pack(fill=tk.X, pady=(0, 25))

# ==================== INPUT SECTION ====================
input_section = tk.Frame(main_container, bg="#1A1D23")
input_section.pack(fill=tk.X, pady=(0, 25))

input_label = tk.Label(input_section, text="🌐 Enter Website URLs to Block:", 
                      font=(font_name, 13, "bold"), 
                      bg="#1A1D23", fg="#F0F6FC")
input_label.pack(anchor=tk.W, pady=(0, 8))

# Modern input field with shadow effect
entry_container = tk.Frame(input_section, bg="#21262D", relief=tk.SOLID, bd=1)
entry_container.pack(fill=tk.X, pady=(0, 8))

entry = tk.Entry(entry_container, font=(font_name, 13), 
                bg="#21262D", fg="#F0F6FC", 
                insertbackground="#58A6FF", bd=0, 
                relief=tk.FLAT)
entry.pack(fill=tk.X, padx=15, pady=12)

# Placeholder functionality
entry.insert(0, placeholder_text)
entry.config(fg="#8B949E")

def on_entry_click(event):
    if entry.get() == placeholder_text:
        entry.delete(0, tk.END)
        entry.config(fg="#F0F6FC")

def on_entry_leave(event):
    if entry.get() == "":
        entry.insert(0, placeholder_text)
        entry.config(fg="#8B949E")

entry.bind("<FocusIn>", on_entry_click)
entry.bind("<FocusOut>", on_entry_leave)

help_label = tk.Label(input_section, text="💡 Example: facebook.com, youtube.com, instagram.com", 
                     font=(font_name, 10), 
                     bg="#1A1D23", fg="#8B949E")
help_label.pack(anchor=tk.W)

# ==================== BUTTONS SECTION ====================
buttons_section = tk.Frame(main_container, bg="#1A1D23")
buttons_section.pack(fill=tk.X, pady=(0, 25))

def create_professional_button(parent, text, bg_color, hover_color, command, width=18):
    btn = tk.Button(parent, text=text, 
                   font=(font_name, 11, "bold"), 
                   bg=bg_color, fg="#FFFFFF", 
                   command=command, relief=tk.FLAT, 
                   bd=0, padx=15, pady=10,
                   width=width, cursor="hand2")
    
    def on_enter(e):
        btn.config(bg=hover_color, relief=tk.RAISED, bd=1)
    
    def on_leave(e):
        btn.config(bg=bg_color, relief=tk.FLAT, bd=0)
    
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn

# Primary actions - perfectly centered
primary_container = tk.Frame(buttons_section, bg="#1A1D23")
primary_container.pack(pady=(0, 15))

primary_frame = tk.Frame(primary_container, bg="#1A1D23")
primary_frame.pack()

block_btn = create_professional_button(primary_frame, "🚫 Block Websites", "#DC3545", "#C82333", block_website)
block_btn.grid(row=0, column=0, padx=(0, 15))

unblock_btn = create_professional_button(primary_frame, "✅ Unblock Websites", "#28A745", "#218838", lambda: unblock_website())
unblock_btn.grid(row=0, column=1, padx=(15, 0))

# Secondary actions - perfectly centered
secondary_container = tk.Frame(buttons_section, bg="#1A1D23")
secondary_container.pack()

secondary_frame = tk.Frame(secondary_container, bg="#1A1D23")
secondary_frame.pack()

schedule_btn = create_professional_button(secondary_frame, "📅 Schedule Block", "#FD7E14", "#E8630A", schedule_block)
schedule_btn.grid(row=0, column=0, padx=(0, 10))

temp_btn = create_professional_button(secondary_frame, "⏰ Temporary Block", "#6F42C1", "#5A2D91", temporary_block)
temp_btn.grid(row=0, column=1, padx=(10, 10))

flush_btn = create_professional_button(secondary_frame, "🔄 Flush DNS", "#0D6EFD", "#0B5ED7", flush_dns)
flush_btn.grid(row=0, column=2, padx=(10, 0))

# ==================== BLOCKED SITES SECTION ====================
sites_section = tk.Frame(main_container, bg="#1A1D23")
sites_section.pack(fill=tk.BOTH, expand=True)

# Header with perfect alignment
sites_header = tk.Frame(sites_section, bg="#1A1D23")
sites_header.pack(fill=tk.X, pady=(0, 12))

sites_title = tk.Label(sites_header, text="📋 Currently Blocked Websites", 
                      font=(font_name, 15, "bold"), 
                      bg="#1A1D23", fg="#F0F6FC")
sites_title.pack(side=tk.LEFT)

count_label = tk.Label(sites_header, text="0 sites blocked", 
                      font=(font_name, 12, "bold"), 
                      bg="#1A1D23", fg="#FD7E14")
count_label.pack(side=tk.RIGHT)

# Enhanced listbox with modern styling
list_container = tk.Frame(sites_section, bg="#30363D", relief=tk.SOLID, bd=2)
list_container.pack(fill=tk.BOTH, expand=True, pady=(0, 12))

list_frame = tk.Frame(list_container, bg="#21262D")
list_frame.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

# Custom scrollbar
scrollbar = tk.Scrollbar(list_frame, bg="#30363D", troughcolor="#21262D", 
                        activebackground="#58A6FF", width=16)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

listbox = tk.Listbox(list_frame, font=(font_name, 12), 
                    bg="#21262D", fg="#F0F6FC", 
                    selectbackground="#58A6FF", 
                    selectforeground="#FFFFFF",
                    yscrollcommand=scrollbar.set, 
                    bd=0, relief=tk.FLAT,
                    activestyle='none',
                    highlightthickness=0,
                    selectmode=tk.SINGLE)
listbox.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
scrollbar.config(command=listbox.yview)

# Enhanced instructions with better formatting
instructions_frame = tk.Frame(sites_section, bg="#1A1D23")
instructions_frame.pack(fill=tk.X)

instructions = tk.Label(instructions_frame, 
                       text="💡 Double-click any website to unblock it instantly", 
                       font=(font_name, 11), 
                       bg="#1A1D23", fg="#8B949E")
instructions.pack(side=tk.LEFT)

status_label = tk.Label(instructions_frame, 
                       text="✨ Ready", 
                       font=(font_name, 11, "bold"), 
                       bg="#1A1D23", fg="#28A745")
status_label.pack(side=tk.RIGHT)

listbox.bind("<Double-Button-1>", lambda e: listbox_double_click(e))

# Load initial sites
load_blocked_sites()
threading.Thread(target=background_scheduler, daemon=True).start()

root.mainloop()
