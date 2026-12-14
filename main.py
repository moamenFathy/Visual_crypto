"""Visual Cryptography (2-out-of-2 Secret Sharing) GUI Application.

This module provides a Tkinter desktop application implementing Naor-Shamir
2-out-of-2 visual cryptography with 2x2 subpixel expansion. It supports two
workflows:
1. Select an image -> generate two secret shares -> reconstruct the image.
2. Upload custom Share 1 and/or Share 2 images (for test cases) -> overlay and
   reconstruct the combined result.
"""

# Standard GUI toolkit and dialogs for file picking and alert popups
import tkinter as tk
from tkinter import filedialog, messagebox

# Pillow modules for loading/resizing images, converting to Tkinter photos,
# and computing fast pixel-wise darker overlays (simulating stacked transparencies)
from PIL import Image, ImageTk, ImageChops

# Used to pick random 2x2 subpixel patterns during share generation
import random


class VisualCryptographyApp:
    """Main GUI controller for loading images, generating or uploading shares, and reconstructing."""

    def __init__(self, root):
        """Build the application window, initialize state, and lay out all widgets."""
        # Configure the main window title and maximize it on launch
        self.root = root
        self.root.title("Visual Cryptography - 2 out of 2")
        self.root.state("zoomed")

        # Core image state: grayscale input image and the two share images
        self.original_image = None
        self.share1 = None
        self.share2 = None

        # --- Header section: application title and scheme subtitle ---
        title = tk.Label(
            root,
            text="Visual Cryptography",
            font=("Arial", 24, "bold")
        )
        title.pack(pady=8)

        subtitle = tk.Label(
            root,
            text="2 out of 2 Secret Sharing Scheme",
            font=("Arial", 13)
        )
        subtitle.pack()

        # --- Action buttons row: select/generate flow + upload custom shares + reconstruct ---
        button_frame = tk.Frame(root)
        button_frame.pack(pady=10)

        tk.Button(
            button_frame,
            text="Select Image",
            width=16,
            command=self.select_image
        ).grid(row=0, column=0, padx=8)

        tk.Button(
            button_frame,
            text="Generate Shares",
            width=16,
            command=self.generate_shares
        ).grid(row=0, column=1, padx=8)

        tk.Button(
            button_frame,
            text="Upload Share 1",
            width=16,
            command=lambda: self.upload_share(1)
        ).grid(row=0, column=2, padx=8)

        tk.Button(
            button_frame,
            text="Upload Share 2",
            width=16,
            command=lambda: self.upload_share(2)
        ).grid(row=0, column=3, padx=8)

        tk.Button(
            button_frame,
            text="Reconstruct Image",
            width=16,
            command=self.reconstruct_image
        ).grid(row=0, column=4, padx=8)

        # --- 2x2 Image display grid: Original, Share 1, Share 2, and Reconstructed ---
        self.image_frame = tk.Frame(root)
        self.image_frame.pack(pady=5, expand=True)

        # Maps panel names to their Tkinter Label widgets for easy updates
        self.labels = {}

        names = [
            "Original Image",
            "Share 1",
            "Share 2",
            "Reconstructed Image"
        ]

        for index, name in enumerate(names):
            # Arrange the 4 panels into a 2x2 grid (rows 0..1, cols 0..1)
            row = index // 2
            col = index % 2

            frame = tk.Frame(
                self.image_frame,
                bd=2,
                relief="groove",
                padx=8,
                pady=5
            )

            frame.grid(
                row=row,
                column=col,
                padx=12,
                pady=6
            )

            # Panel heading
            tk.Label(
                frame,
                text=name,
                font=("Arial", 13, "bold")
            ).pack(pady=4)

            # Fixed-size container so images do not resize the grid cells dynamically
            img_box = tk.Frame(
                frame,
                width=380,
                height=200,
                bg="#eeeeee"
            )
            img_box.pack_propagate(False)  # Lock container to 380x200 regardless of child size
            img_box.pack()

            label = tk.Label(
                img_box,
                text="No Image",
                bg="#eeeeee",
                font=("Arial", 12)
            )

            label.pack(expand=True, fill="both")

            self.labels[name] = label

        # --- Bottom status bar for user feedback ---
        self.status = tk.Label(
            root,
            text="Select an image to generate shares, or upload Share 1 and Share 2 directly.",
            font=("Arial", 11),
            fg="blue"
        )
        self.status.pack(pady=8)

    def select_image(self):
        """Open a file picker, load the chosen image as grayscale, and clear old shares."""
        file_path = filedialog.askopenfilename(
            filetypes=[
                ("Image Files", "*.png *.jpg *.jpeg *.bmp")
            ]
        )

        # User cancelled the file dialog
        if not file_path:
            return

        try:
            # Convert to 8-bit grayscale ("L") so thresholding (< 128) is straightforward
            image = Image.open(file_path).convert("L")

            # Downscale large images to keep 2x2 share generation fast and responsive
            image.thumbnail((350, 350))

            self.original_image = image

            # Clear any shares from a previous image or manual upload
            self.share1 = None
            self.share2 = None

            # Show the newly loaded image and reset the other three panels
            self.display_image(
                image,
                "Original Image"
            )

            self.clear_image("Share 1")
            self.clear_image("Share 2")
            self.clear_image("Reconstructed Image")

            self.status.config(
                text="Image loaded successfully!"
            )

        except Exception as e:
            # Surface file-read or decoding errors in a popup dialog
            messagebox.showerror(
                "Image Error",
                str(e)
            )

    def upload_share(self, share_number):
        """Load a custom share image from disk into Share 1 or Share 2 for reconstruction."""
        file_path = filedialog.askopenfilename(
            filetypes=[
                ("Image Files", "*.png *.jpg *.jpeg *.bmp")
            ]
        )

        # User cancelled the file dialog
        if not file_path:
            return

        try:
            # Convert uploaded share to grayscale ("L") so overlay works uniformly
            image = Image.open(file_path).convert("L")

            if share_number == 1:
                self.share1 = image
                self.display_image(image, "Share 1")
            else:
                self.share2 = image
                self.display_image(image, "Share 2")

            # Clear any stale reconstruction until the user clicks Reconstruct Image
            self.clear_image("Reconstructed Image")

            if self.share1 is not None and self.share2 is not None:
                self.status.config(
                    text=f"Share {share_number} uploaded! Both shares are ready to reconstruct."
                )
            else:
                self.status.config(
                    text=f"Share {share_number} uploaded! Upload the other share to reconstruct."
                )

        except Exception as e:
            # Surface file-read or decoding errors in a popup dialog
            messagebox.showerror(
                "Image Error",
                str(e)
            )

    def display_image(self, image, name):
        """Resize a PIL image to fit the preview box and display it in the named panel."""
        # Work on a copy so thumbnail() does not shrink the underlying full-resolution image
        display = image.copy()

        display.thumbnail((380, 200))

        photo = ImageTk.PhotoImage(display)

        self.labels[name].config(
            image=photo,
            text=""
        )

        # Keep an explicit reference on the widget; otherwise Tkinter's PhotoImage gets GC'd
        self.labels[name].image = photo

    def clear_image(self, name):
        """Reset the named panel back to its empty 'No Image' placeholder."""
        self.labels[name].config(
            image="",
            text="No Image"
        )

        self.labels[name].image = None

    def generate_shares(self):
        """Encode the original image into two 2x2-expanded secret shares."""
        if self.original_image is None:

            messagebox.showwarning(
                "Warning",
                "Please select an image first!"
            )
            return

        width, height = self.original_image.size
        pixels = self.original_image.load()

        # Each original pixel expands into a 2x2 block, doubling both width and height
        share1 = Image.new("L", (width * 2, height * 2))
        share2 = Image.new("L", (width * 2, height * 2))

        # Direct pixel-access objects for fast inner-loop writes
        s1 = share1.load()
        s2 = share2.load()

        # All 6 balanced 2x2 subpixel patterns (each has 2 black=0 and 2 white=255 subpixels).
        # Because every block has the exact same 50% black/white ratio, either share alone
        # looks like uniform random noise and reveals zero information about the secret image.
        patterns = [
            (0, 0, 255, 255),
            (0, 255, 0, 255),
            (0, 255, 255, 0),
            (255, 0, 0, 255),
            (255, 0, 255, 0),
            (255, 255, 0, 0),
        ]

        def set_block(grid, bx, by, vals):
            """Write a 4-tuple of subpixel values into the 2x2 block at (bx, by)."""
            grid[2 * bx, 2 * by] = vals[0]
            grid[2 * bx + 1, 2 * by] = vals[1]
            grid[2 * bx, 2 * by + 1] = vals[2]
            grid[2 * bx + 1, 2 * by + 1] = vals[3]

        for y in range(height):
            for x in range(width):
                p1 = random.choice(patterns)

                if pixels[x, y] < 128:
                    # Secret black pixel -> use complementary pattern on Share 2 so
                    # overlaying (min) turns all 4 subpixels black (0)
                    p2 = [255 - v for v in p1]
                else:
                    # Secret white pixel -> use identical pattern on Share 2 so
                    # overlaying preserves 2 white subpixels (50% gray = "white")
                    p2 = p1

                # Expand pixel into 2x2 subpixels on both shares
                set_block(s1, x, y, p1)
                set_block(s2, x, y, p2)

        self.share1 = share1
        self.share2 = share2

        # Display both generated shares and wait for reconstruction
        self.display_image(
            self.share1,
            "Share 1"
        )

        self.display_image(
            self.share2,
            "Share 2"
        )

        self.clear_image("Reconstructed Image")

        self.status.config(
            text="Two shares generated successfully!"
        )

    def reconstruct_image(self):
        """Overlay Share 1 and Share 2 pixel-wise and display the reconstructed image."""
        if self.share1 is None or self.share2 is None:

            messagebox.showwarning(
                "Warning",
                "Please generate or upload both shares first!"
            )
            return

        s1 = self.share1
        s2 = self.share2

        # If uploaded test-case shares have different dimensions, match Share 2 to Share 1
        # using nearest-neighbor resizing to preserve crisp black/white subpixels
        if s1.size != s2.size:
            s2 = s2.resize(s1.size, Image.Resampling.NEAREST)

        # ImageChops.darker computes min(pixel1, pixel2) in C, matching physical overlay
        result = ImageChops.darker(s1, s2)

        self.display_image(
            result,
            "Reconstructed Image"
        )

        self.status.config(
            text="Secret image reconstructed successfully!"
        )


# Entry point: create the Tkinter root window, mount the app, and start the event loop
if __name__ == "__main__":

    root = tk.Tk()

    app = VisualCryptographyApp(root)

    root.mainloop()
