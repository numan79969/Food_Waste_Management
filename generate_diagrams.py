"""
Generate clean DFD and ERD diagrams for Food Waste Management synopsis.
Produces PNG images and updates the DOCX file.

Usage:  pip install matplotlib pillow python-docx
        python generate_diagrams.py
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon
import numpy as np
import os, zipfile, shutil, tempfile

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DFD_PATH = os.path.join(OUTPUT_DIR, "food_waste_dfd_visual.png")
ERD_PATH = os.path.join(OUTPUT_DIR, "food_waste_erd_visual.png")
DOCX_PATH = os.path.join(OUTPUT_DIR, "food_waste_management_synopsis_14032026.docx")

# ─────────────────────  HELPER FUNCTIONS  ─────────────────────

def draw_stick_figure(ax, x, y, label, scale=1.0):
    s = 0.028 * scale
    head = plt.Circle((x, y + s*4.5), s*0.9, fill=False, ec='black', lw=1.5, zorder=5)
    ax.add_patch(head)
    ax.plot([x, x], [y + s*3.6, y + s*1.2], color='black', lw=1.5, zorder=5)
    ax.plot([x - s*1.6, x + s*1.6], [y + s*2.6, y + s*2.6], color='black', lw=1.5, zorder=5)
    ax.plot([x, x - s*1.3], [y + s*1.2, y - s*0.3], color='black', lw=1.5, zorder=5)
    ax.plot([x, x + s*1.3], [y + s*1.2, y - s*0.3], color='black', lw=1.5, zorder=5)
    ax.text(x, y - s*2.2, label, ha='center', va='top', fontsize=10, fontweight='bold', zorder=5)

def draw_process_circle(ax, x, y, lines, r=0.08):
    circle = plt.Circle((x, y), r, fill=True, fc='white', ec='black', lw=1.8, zorder=4)
    ax.add_patch(circle)
    total = len(lines)
    for i, line in enumerate(lines):
        offset = (i - (total - 1) / 2) * 0.018
        ax.text(x, y + offset, line, ha='center', va='center', fontsize=7.5, fontweight='bold', zorder=5)

def draw_rectangle_box(ax, x, y, lines, w=0.16, h=0.055):
    rect = FancyBboxPatch((x - w/2, y - h/2), w, h,
                          boxstyle="round,pad=0.008", fill=True, fc='white',
                          ec='black', lw=1.5, zorder=4)
    ax.add_patch(rect)
    total = len(lines)
    for i, line in enumerate(lines):
        offset = (i - (total - 1) / 2) * 0.016
        ax.text(x, y + offset, line, ha='center', va='center', fontsize=7.5, fontweight='bold', zorder=5)

def draw_cylinder(ax, x, y, title_lines, items, w=0.14, h=0.12):
    rect = FancyBboxPatch((x - w/2, y - h/2), w, h,
                          boxstyle="round,pad=0.005", fill=True, fc='#f0f0f0',
                          ec='black', lw=1.5, zorder=4)
    ax.add_patch(rect)
    ell_top = matplotlib.patches.Ellipse((x, y + h/2), w, 0.03, fill=True,
                                          fc='#e0e0e0', ec='black', lw=1.5, zorder=5)
    ax.add_patch(ell_top)
    start_y = y + h/2 - 0.02
    for i, t in enumerate(title_lines):
        ax.text(x, start_y - i * 0.016, t, ha='center', va='center',
                fontsize=7, fontweight='bold', zorder=6)
    for j, item in enumerate(items):
        ax.text(x, start_y - len(title_lines) * 0.016 - j * 0.016 - 0.008,
                "• " + item, ha='center', va='center', fontsize=6, zorder=6)

def draw_arrow(ax, x1, y1, x2, y2, label='', label_side='above', color='black'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color, lw=1.3, shrinkA=3, shrinkB=3),
                zorder=3)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        length = max(np.sqrt(dx**2 + dy**2), 0.001)
        nx, ny = -dy / length, dx / length
        off = 0.018 if label_side == 'above' else -0.018
        ax.text(mx + nx * off, my + ny * off, label, ha='center', va='center',
                fontsize=6.5, fontstyle='italic', zorder=6)


# ═══════════════════  DFD DIAGRAM  ═══════════════════

def generate_dfd():
    fig, ax = plt.subplots(1, 1, figsize=(10, 7))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect('equal')
    ax.axis('off')

    ax.text(0.5, 0.97, "Food Waste Management System – DFD", ha='center', va='top',
            fontsize=14, fontweight='bold')

    # ── External entities (stick figures) ──
    draw_stick_figure(ax, 0.08, 0.72, "Donor")
    draw_stick_figure(ax, 0.92, 0.72, "Admin")
    draw_stick_figure(ax, 0.08, 0.30, "Receiver")
    draw_stick_figure(ax, 0.92, 0.30, "Volunteer")

    # ── Processes ──
    draw_rectangle_box(ax, 0.32, 0.82, ["1.0 Food Listing", "Interface"], w=0.17, h=0.055)
    draw_rectangle_box(ax, 0.70, 0.82, ["3.0 Admin", "Interface"], w=0.15, h=0.055)
    draw_process_circle(ax, 0.50, 0.58, ["2.0", "Food Share", "Management", "System"], r=0.10)

    # ── Data Store ──
    draw_cylinder(ax, 0.75, 0.18, ["Data Storage", "Database"],
                  ["USER RECORDS", "FOOD LISTINGS", "PICKUP RECORDS"], w=0.18, h=0.14)

    # ── Matching Engine ──
    ell = matplotlib.patches.Ellipse((0.28, 0.18), 0.18, 0.07, fill=True,
                                      fc='white', ec='black', lw=1.5, zorder=4)
    ax.add_patch(ell)
    ax.text(0.28, 0.19, "Matching &", ha='center', va='center', fontsize=7.5, fontweight='bold', zorder=5)
    ax.text(0.28, 0.17, "Allocation Engine", ha='center', va='center', fontsize=7.5, fontweight='bold', zorder=5)

    # ── Arrows ──
    # Donor -> 1.0 Food Listing
    draw_arrow(ax, 0.13, 0.78, 0.23, 0.82, "Food Details", 'above')
    # 1.0 -> Donor (approval)
    draw_arrow(ax, 0.23, 0.80, 0.13, 0.74, "Approval/Rejection", 'below')
    # 1.0 -> 2.0 center
    draw_arrow(ax, 0.35, 0.79, 0.44, 0.66, "Listing Data", 'above')
    # 3.0 -> Admin
    draw_arrow(ax, 0.78, 0.82, 0.88, 0.80, "View Reports", 'above')
    # Admin -> 3.0
    draw_arrow(ax, 0.88, 0.76, 0.78, 0.80, "Manage System", 'below')
    # 3.0 -> 2.0
    draw_arrow(ax, 0.65, 0.79, 0.57, 0.66, "Admin Actions", 'above')
    # 2.0 -> Receiver
    draw_arrow(ax, 0.42, 0.52, 0.14, 0.38, "Available Listings", 'above')
    # Receiver -> 2.0
    draw_arrow(ax, 0.14, 0.34, 0.42, 0.50, "Pickup Requests", 'below')
    # 2.0 -> Volunteer
    draw_arrow(ax, 0.58, 0.52, 0.87, 0.38, "Pickup Assignment", 'above')
    # Volunteer -> 2.0
    draw_arrow(ax, 0.87, 0.34, 0.58, 0.50, "Delivery Status", 'below')
    # 2.0 -> Matching Engine
    draw_arrow(ax, 0.44, 0.49, 0.32, 0.22, "Match Request", 'above')
    # Matching Engine -> 2.0
    draw_arrow(ax, 0.34, 0.22, 0.46, 0.49, "Result", 'below')
    # 2.0 -> Data Store
    draw_arrow(ax, 0.57, 0.50, 0.68, 0.26, "Store Data", 'above')
    # Data Store -> 2.0
    draw_arrow(ax, 0.70, 0.26, 0.59, 0.50, "Fetch Data", 'below')

    fig.tight_layout(pad=0.5)
    fig.savefig(DFD_PATH, dpi=200, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print(f"DFD saved to {DFD_PATH}")


# ═══════════════════  ERD DIAGRAM (Chen Notation)  ═══════════════════

def _oval(ax, cx, cy, text, w=0.085, h=0.028, bold=False, underline=False):
    """Draw an attribute oval."""
    e = matplotlib.patches.Ellipse((cx, cy), w, h, fill=True, fc='white',
                                    ec='black', lw=1.0, zorder=4)
    ax.add_patch(e)
    fs = 5.5
    fw = 'bold' if bold else 'normal'
    if underline:
        ax.text(cx, cy, text, ha='center', va='center', fontsize=fs, fontweight=fw,
                zorder=5, style='italic',
                bbox=dict(facecolor='none', edgecolor='none'))
        # underline via a line below text
        ax.plot([cx - len(text)*0.0025, cx + len(text)*0.0025], [cy - 0.005, cy - 0.005],
                color='black', lw=0.8, zorder=5)
    else:
        ax.text(cx, cy, text, ha='center', va='center', fontsize=fs, fontweight=fw, zorder=5)
    return cx, cy

def _entity(ax, cx, cy, name, w=0.12, h=0.04):
    """Draw an entity rectangle."""
    rect = FancyBboxPatch((cx - w/2, cy - h/2), w, h,
                          boxstyle="square,pad=0.003", fill=True, fc='#f8f8f8',
                          ec='black', lw=1.8, zorder=4)
    ax.add_patch(rect)
    ax.text(cx, cy, name, ha='center', va='center', fontsize=7, fontweight='bold', zorder=5)
    return cx, cy

def _diamond(ax, cx, cy, text, size=0.035):
    """Draw a relationship diamond."""
    s = size
    pts = np.array([[cx, cy + s*0.7], [cx + s, cy], [cx, cy - s*0.7], [cx - s, cy]])
    poly = Polygon(pts, closed=True, fill=True, fc='white', ec='black', lw=1.2, zorder=4)
    ax.add_patch(poly)
    ax.text(cx, cy, text, ha='center', va='center', fontsize=5.5, fontweight='bold', zorder=5)

def _line(ax, x1, y1, x2, y2, lw=0.8):
    """Draw a connecting line."""
    ax.plot([x1, x2], [y1, y2], color='black', lw=lw, zorder=2)

def _card(ax, x1, y1, x2, y2, c1, c2):
    """Draw cardinality labels near endpoints."""
    dx, dy = x2 - x1, y2 - y1
    length = max(np.sqrt(dx**2 + dy**2), 0.001)
    nx, ny = -dy / length, dx / length
    off = 0.012
    ax.text(x1 + dx*0.15 + nx*off, y1 + dy*0.15 + ny*off, c1,
            ha='center', va='center', fontsize=5, color='#444', zorder=6)
    ax.text(x1 + dx*0.85 + nx*off, y1 + dy*0.85 + ny*off, c2,
            ha='center', va='center', fontsize=5, color='#444', zorder=6)


def generate_erd():
    fig, ax = plt.subplots(1, 1, figsize=(18, 14))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect('equal')
    ax.axis('off')

    ax.text(0.50, 0.98, "Food Waste Management System – Entity Relationship Diagram (ERD)",
            ha='center', va='top', fontsize=15, fontweight='bold')

    # ── ENTITY POSITIONS ──
    # Layout: wide spacing to avoid overlaps
    #
    #  Row 1 (y=0.88):  users (center)
    #  Row 2 (y=0.68):  donor_profiles (left), food_categories (center), receiver_profiles (right)
    #  Row 3 (y=0.48):  food_listings (left-center), pickup_requests (right-center)
    #  Row 4 (y=0.28):  volunteer_profiles (left), pickup_assignments (center)
    #  Row 5 (y=0.10):  deliveries (center-right)

    E = {}

    E['users']              = (0.50, 0.88)
    E['donor_profiles']     = (0.14, 0.68)
    E['food_categories']    = (0.50, 0.68)
    E['receiver_profiles']  = (0.86, 0.68)
    E['food_listings']      = (0.30, 0.48)
    E['pickup_requests']    = (0.70, 0.48)
    E['volunteer_profiles'] = (0.12, 0.28)
    E['pickup_assignments'] = (0.45, 0.28)
    E['deliveries']         = (0.72, 0.10)

    EW = 0.11  # entity rect half-width approx
    EH = 0.03

    # Draw entities
    for name, (cx, cy) in E.items():
        nice = name.replace('_', ' ')
        _entity(ax, cx, cy, nice, w=0.12, h=0.035)

    # ── ATTRIBUTES ──
    # Placed far from relationship lines, radiating outward from entities.

    # --- users (top center) – attrs go UP and to sides ---
    ux, uy = E['users']
    for (ox, oy, txt, ul) in [
        (-0.18, +0.055, "user_id", True),
        (-0.07, +0.055, "full_name", False),
        (+0.07, +0.055, "email", False),
        (+0.18, +0.055, "phone", False),
    ]:
        _oval(ax, ux+ox, uy+oy, txt, underline=ul)
        _line(ax, ux+ox, uy+oy, ux, uy)

    # --- donor_profiles (top-left) – attrs radiate LEFT and UP ---
    dx_, dy_ = E['donor_profiles']
    for (ox, oy, txt, ul) in [
        (-0.09, +0.05, "donor_id", True),
        (+0.00, +0.06, "org_name", False),
        (-0.10, -0.045, "donor_type", False),
        (+0.00, -0.055, "address", False),
    ]:
        _oval(ax, dx_+ox, dy_+oy, txt, underline=ul)
        _line(ax, dx_+ox, dy_+oy, dx_, dy_)

    # --- receiver_profiles (top-right) – attrs radiate RIGHT and UP ---
    rx, ry = E['receiver_profiles']
    for (ox, oy, txt, ul) in [
        (+0.09, +0.05, "receiver_id", True),
        (+0.00, +0.06, "org_name", False),
        (+0.10, -0.045, "address", False),
        (+0.00, -0.055, "capacity", False),
    ]:
        _oval(ax, rx+ox, ry+oy, txt, underline=ul)
        _line(ax, rx+ox, ry+oy, rx, ry)

    # --- food_categories (center row2) – attrs go UP only ---
    fcx, fcy = E['food_categories']
    for (ox, oy, txt, ul) in [
        (-0.08, +0.05, "category_id", True),
        (+0.08, +0.05, "category_name", False),
    ]:
        _oval(ax, fcx+ox, fcy+oy, txt, underline=ul)
        _line(ax, fcx+ox, fcy+oy, fcx, fcy)

    # --- food_listings (left-center row3) – attrs go LEFT ---
    flx, fly = E['food_listings']
    for (ox, oy, txt, ul) in [
        (-0.14, +0.04, "listing_id", True),
        (-0.14, -0.00, "food_title", False),
        (-0.14, -0.04, "quantity", False),
        (+0.00, +0.06, "expiry_time", False),
        (+0.00, -0.055, "listing_status", False),
    ]:
        _oval(ax, flx+ox, fly+oy, txt, underline=ul)
        _line(ax, flx+ox, fly+oy, flx, fly)

    # --- pickup_requests (right-center row3) – attrs go RIGHT ---
    prx, pry = E['pickup_requests']
    for (ox, oy, txt, ul) in [
        (+0.14, +0.04, "request_id", True),
        (+0.14, -0.00, "requested_qty", False),
        (+0.14, -0.04, "request_status", False),
    ]:
        _oval(ax, prx+ox, pry+oy, txt, underline=ul)
        _line(ax, prx+ox, pry+oy, prx, pry)

    # --- volunteer_profiles (left row4) – attrs go LEFT ---
    vx, vy = E['volunteer_profiles']
    for (ox, oy, txt, ul) in [
        (-0.09, +0.045, "volunteer_id", True),
        (+0.00, +0.055, "vehicle_type", False),
        (-0.09, -0.04, "is_available", False),
    ]:
        _oval(ax, vx+ox, vy+oy, txt, underline=ul)
        _line(ax, vx+ox, vy+oy, vx, vy)

    # --- pickup_assignments (center row4) – attrs go DOWN-LEFT ---
    pax, pay = E['pickup_assignments']
    for (ox, oy, txt, ul) in [
        (+0.00, +0.055, "assignment_id", True),
        (+0.14, +0.00, "assignment_status", False),
    ]:
        _oval(ax, pax+ox, pay+oy, txt, underline=ul)
        _line(ax, pax+ox, pay+oy, pax, pay)

    # --- deliveries (bottom-right) – attrs go RIGHT ---
    dlx, dly = E['deliveries']
    for (ox, oy, txt, ul) in [
        (+0.12, +0.04, "delivery_id", True),
        (+0.12, -0.03, "delivery_status", False),
    ]:
        _oval(ax, dlx+ox, dly+oy, txt, underline=ul)
        _line(ax, dlx+ox, dly+oy, dlx, dly)

    # ── RELATIONSHIPS (diamonds + lines) ──
    # Lines only connect entities via relationship diamonds at midpoints.
    # All relationship lines are straight entity->diamond->entity.

    def _rel(e1_name, e2_name, rel_label, c1, c2):
        """Draw relationship diamond at midpoint and connect with lines."""
        x1, y1 = E[e1_name]
        x2, y2 = E[e2_name]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        _diamond(ax, mx, my, rel_label, size=0.032)
        _line(ax, x1, y1, mx, my, lw=1.2)
        _line(ax, mx, my, x2, y2, lw=1.2)
        _card(ax, x1, y1, mx, my, c1, "")
        _card(ax, mx, my, x2, y2, "", c2)

    _rel('users', 'donor_profiles',    "is a",     "1", "1")
    _rel('users', 'receiver_profiles', "is a",     "1", "1")
    _rel('donor_profiles', 'food_listings', "creates", "1", "N")
    _rel('food_categories', 'food_listings', "has",  "1", "N")
    _rel('food_listings', 'pickup_requests', "receives", "1", "N")
    _rel('receiver_profiles', 'pickup_requests', "makes", "1", "N")
    _rel('pickup_requests', 'pickup_assignments', "assigned\nto", "1", "1")
    _rel('volunteer_profiles', 'pickup_assignments', "handles", "1", "N")
    _rel('pickup_assignments', 'deliveries', "tracks", "1", "1")

    fig.tight_layout(pad=0.5)
    fig.savefig(ERD_PATH, dpi=200, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print(f"ERD saved to {ERD_PATH}")


# ═══════════════════  UPDATE DOCX  ═══════════════════

def update_docx():
    """Replace the two images inside the DOCX (which is a ZIP)."""
    if not os.path.exists(DOCX_PATH):
        print(f"DOCX not found at {DOCX_PATH}, skipping DOCX update.")
        return

    tmp_dir = tempfile.mkdtemp()
    try:
        # Extract docx
        with zipfile.ZipFile(DOCX_PATH, 'r') as z:
            z.extractall(tmp_dir)

        # Find existing image files in word/media/
        media_dir = os.path.join(tmp_dir, "word", "media")
        if not os.path.isdir(media_dir):
            print("No media directory found in DOCX. Images may use a different structure.")
            return

        images = sorted(os.listdir(media_dir))
        print(f"Found images in DOCX: {images}")

        # Map: first image = DFD, second image = ERD (based on order in document.xml)
        # We look for filenames containing 'dfd' or 'erd', or fall back to order
        dfd_target = None
        erd_target = None
        for img in images:
            lower = img.lower()
            if 'dfd' in lower:
                dfd_target = img
            elif 'erd' in lower:
                erd_target = img

        if not dfd_target and len(images) >= 1:
            dfd_target = images[0]
        if not erd_target and len(images) >= 2:
            erd_target = images[1]

        if dfd_target:
            dest = os.path.join(media_dir, dfd_target)
            ext = os.path.splitext(dfd_target)[1].lower()
            if ext != '.png':
                # rename to png
                new_name = os.path.splitext(dfd_target)[0] + '.png'
                dest = os.path.join(media_dir, dfd_target)
            shutil.copy2(DFD_PATH, dest)
            print(f"Replaced DFD image: {dfd_target}")

        if erd_target:
            dest = os.path.join(media_dir, erd_target)
            shutil.copy2(ERD_PATH, dest)
            print(f"Replaced ERD image: {erd_target}")

        # Repack docx
        backup = DOCX_PATH + ".bak"
        shutil.copy2(DOCX_PATH, backup)
        print(f"Backup created: {backup}")

        with zipfile.ZipFile(DOCX_PATH, 'w', zipfile.ZIP_DEFLATED) as zout:
            for root, dirs, files in os.walk(tmp_dir):
                for f in files:
                    full = os.path.join(root, f)
                    arc = os.path.relpath(full, tmp_dir)
                    zout.write(full, arc)

        print(f"DOCX updated successfully: {DOCX_PATH}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ═══════════════════  MAIN  ═══════════════════

if __name__ == "__main__":
    print("Generating DFD diagram...")
    generate_dfd()
    print()
    print("Generating ERD diagram...")
    generate_erd()
    print()
    print("Updating DOCX file...")
    update_docx()
    print("\nDone!")
