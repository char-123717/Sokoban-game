import pygame
import math

class Button:
    def __init__(self, x, y, width, height, text, font, action=None, bg_color=(200, 200, 200), text_color=(0, 0, 0)):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.action = action
        self.bg_color = bg_color
        self.text_color = text_color
        self.hover_color = (170, 170, 170)

    def draw(self, surface):
        mouse_pos = pygame.mouse.get_pos()
        color = self.hover_color if self.rect.collidepoint(mouse_pos) else self.bg_color
        
        pygame.draw.rect(surface, color, self.rect)
        pygame.draw.rect(surface, (0, 0, 0), self.rect, 2) # Border

        text_surf = self.font.render(str(self.text), True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.rect.collidepoint(event.pos):
                if self.action:
                    self.action()
                return True
        return False

class Menu:
    def __init__(self, screen, font, levels, on_select_level, on_close):
        self.screen = screen
        self.font = font
        self.levels = levels
        self.on_select_level = on_select_level
        self.on_close = on_close
        
        # Grid Configuration
        self.scroll_y = 0
        self.cols = 8  
        self.btn_size = 50
        self.gap = 10
        
        # Menu Dimensions
        self.width = 530
        self.height = 500
        self.x = (screen.get_width() - self.width) // 2
        self.y = (screen.get_height() - self.height) // 2
        
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)
        self.close_button = Button(self.x + self.width - 30, self.y + 5, 25, 25, "X", font, on_close, (255, 100, 100))
        
        # List Area
        self.list_rect = pygame.Rect(self.x + 20, self.y + 50, self.width - 40, self.height - 70)
        
        # Calculate max scroll
        rows = math.ceil(len(self.levels) / self.cols)
        total_content_height = rows * (self.btn_size + self.gap)
        self.max_scroll = max(0, total_content_height - self.list_rect.height)

    def draw(self):
        # 1. Background Overlay (Darken background)
        s = pygame.Surface((self.screen.get_width(), self.screen.get_height()))
        s.set_alpha(128)
        s.fill((0, 0, 0))
        self.screen.blit(s, (0, 0))

        # 2. Main Menu Box
        pygame.draw.rect(self.screen, (240, 240, 240), self.rect)
        pygame.draw.rect(self.screen, (0, 0, 0), self.rect, 3)

        # 3. Title
        title_surf = self.font.render("Select Level", True, (0, 0, 0))
        self.screen.blit(title_surf, (self.x + 20, self.y + 10))

        # 4. Close Button
        self.close_button.draw(self.screen)

        # 5. Grid Area Background
        pygame.draw.rect(self.screen, (255, 255, 255), self.list_rect)
        pygame.draw.rect(self.screen, (0, 0, 0), self.list_rect, 1)

        # 6. Draw Grid Items (With Clipping)
        old_clip = self.screen.get_clip()
        self.screen.set_clip(self.list_rect)

        start_y = self.list_rect.y + 10 - self.scroll_y
        start_x = self.list_rect.x + 10
        
        mouse_pos = pygame.mouse.get_pos()

        for i, level_id in enumerate(self.levels):
            row = i // self.cols
            col = i % self.cols
            
            x = start_x + col * (self.btn_size + self.gap)
            y = start_y + row * (self.btn_size + self.gap)
            
            # Optimization: Skip drawing if outside visible area
            if y + self.btn_size < self.list_rect.y or y > self.list_rect.bottom:
                continue

            btn_rect = pygame.Rect(x, y, self.btn_size, self.btn_size)
            
            # Hover effect
            color = (200, 200, 255)
            if btn_rect.collidepoint(mouse_pos) and self.list_rect.collidepoint(mouse_pos):
                color = (150, 150, 255)
            
            pygame.draw.rect(self.screen, color, btn_rect)
            pygame.draw.rect(self.screen, (0, 0, 0), btn_rect, 1)
            
            text_surf = self.font.render(str(level_id), True, (0, 0, 0))
            text_rect = text_surf.get_rect(center=btn_rect.center)
            self.screen.blit(text_surf, text_rect)

        self.screen.set_clip(old_clip)
        
        # Scrollbar Indicator (Optional but helpful)
        if self.max_scroll > 0:
            scroll_ratio = self.scroll_y / self.max_scroll
            bar_height = max(20, (self.list_rect.height / (self.max_scroll + self.list_rect.height)) * self.list_rect.height)
            bar_pos_y = self.list_rect.y + scroll_ratio * (self.list_rect.height - bar_height)
            pygame.draw.rect(self.screen, (100, 100, 100), (self.list_rect.right - 5, bar_pos_y, 5, bar_height))

    def handle_event(self, event):
        if self.close_button.handle_event(event):
            return True

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 4: # Scroll up
                self.scroll_y = max(0, self.scroll_y - 40)
            elif event.button == 5: # Scroll down
                self.scroll_y = min(self.max_scroll, self.scroll_y + 40)
            elif event.button == 1:
                mouse_pos = event.pos
                if self.list_rect.collidepoint(mouse_pos):
                    # Calculate logic from click position
                    rel_x = mouse_pos[0] - (self.list_rect.x + 10)
                    rel_y = mouse_pos[1] - (self.list_rect.y + 10) + self.scroll_y
                    
                    col = rel_x // (self.btn_size + self.gap)
                    row = rel_y // (self.btn_size + self.gap)
                    
                    # Verify click was inside a button, not the gap
                    offset_x = rel_x % (self.btn_size + self.gap)
                    offset_y = rel_y % (self.btn_size + self.gap)
                    
                    if offset_x <= self.btn_size and offset_y <= self.btn_size:
                        index = int(row * self.cols + col)
                        if 0 <= index < len(self.levels):
                            self.on_select_level(self.levels[index])
                            return True
        return False