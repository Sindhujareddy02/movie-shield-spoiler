from PIL import Image, ImageDraw
import os

def create_shield_icon(size, is_warning=False):
    # Create a new image with a transparent background
    image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    
    # Calculate dimensions
    padding = size // 8
    shield_width = size - (padding * 2)
    shield_height = size - (padding * 2)
    
    # Draw shield
    shield_color = (255, 68, 68) if is_warning else (76, 175, 80)  # Red for warning, green for safe
    draw.rectangle(
        [padding, padding, padding + shield_width, padding + shield_height],
        fill=shield_color,
        outline=(0, 0, 0, 255),
        width=max(1, size // 32)
    )
    
    # Draw film strip holes
    hole_size = size // 8
    hole_positions = [
        (padding + hole_size, padding + hole_size),
        (size - padding - hole_size, padding + hole_size),
        (padding + hole_size, size - padding - hole_size),
        (size - padding - hole_size, size - padding - hole_size)
    ]
    
    for pos in hole_positions:
        draw.ellipse(
            [pos[0] - hole_size//2, pos[1] - hole_size//2,
             pos[0] + hole_size//2, pos[1] + hole_size//2],
            fill=(255, 255, 255, 255)
        )
    
    return image

# Create icons directory if it doesn't exist
if not os.path.exists('icons'):
    os.makedirs('icons')

# Generate icons in different sizes
sizes = {
    'icon16.png': 16,
    'icon48.png': 48,
    'icon128.png': 128,
    'icon_warning.png': 48,
    'icon_safe.png': 48
}

for filename, size in sizes.items():
    is_warning = 'warning' in filename
    icon = create_shield_icon(size, is_warning)
    icon.save(f'icons/{filename}')

print("Icons created successfully!") 