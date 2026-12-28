#import <AppKit/AppKit.h>

extern void *blood_mac_nswindow(uint64_t host);

static NSWindow *window_for(uint64_t host) {
    return (__bridge NSWindow *)blood_mac_nswindow(host);
}

@interface GuttedDragRegion : NSView
@end

@implementation GuttedDragRegion
- (BOOL)acceptsFirstMouse:(NSEvent *)event { return YES; }
- (void)mouseDown:(NSEvent *)event {
    if (event.clickCount == 2) [self.window zoom:nil];
    else [self.window performWindowDragWithEvent:event];
}
@end

uint32_t gutted_frame_configure(uint64_t host, float x, float width, float height) {
    @autoreleasepool {
        NSWindow *window = window_for(host);
        if (!window) return 0;
        window.titleVisibility = NSWindowTitleHidden;
        window.titlebarAppearsTransparent = YES;
        window.titlebarSeparatorStyle = NSTitlebarSeparatorStyleNone;
        [window standardWindowButton:NSWindowCloseButton].hidden = YES;
        [window standardWindowButton:NSWindowMiniaturizeButton].hidden = YES;
        [window standardWindowButton:NSWindowZoomButton].hidden = YES;
        NSView *root = window.contentView;
        GuttedDragRegion *drag = nil;
        for (NSView *child in root.subviews) {
            if ([child isKindOfClass:GuttedDragRegion.class]) drag = (GuttedDragRegion *)child;
        }
        if (!drag) {
            drag = [GuttedDragRegion new];
            drag.autoresizingMask = NSViewMinYMargin | NSViewWidthSizable;
            [root addSubview:drag];
        }
        drag.frame = NSMakeRect(x, NSHeight(root.bounds) - height, width, height);
        return 1;
    }
}

uint32_t gutted_frame_status(uint64_t host) {
    @autoreleasepool {
        return window_for(host).isZoomed ? 4 : 0;
    }
}

uint32_t gutted_frame_check_hits(uint64_t host) {
    @autoreleasepool {
        NSWindow *window = window_for(host);
        if (!window || window.isVisible || !(window.styleMask & NSWindowStyleMaskFullSizeContentView)) return 1;
        if (![window standardWindowButton:NSWindowCloseButton].hidden ||
            ![window standardWindowButton:NSWindowMiniaturizeButton].hidden ||
            ![window standardWindowButton:NSWindowZoomButton].hidden) return 2;
        NSView *root = window.contentView;
        CGFloat y = NSHeight(root.bounds) - 16;
        for (NSView *child in root.subviews) {
            if (![child isKindOfClass:GuttedDragRegion.class]) continue;
            if (!NSPointInRect(NSMakePoint(500, y), child.frame)) return 3;
            if (NSPointInRect(NSMakePoint(120, y), child.frame) || NSPointInRect(NSMakePoint(700, y), child.frame)) return 4;
            return 0;
        }
        return 5;
    }
}

void gutted_frame_perform(uint64_t host, uint32_t action) {
    @autoreleasepool {
        NSWindow *window = window_for(host);
        if (action == 1) [window miniaturize:nil];
        else [window zoom:nil];
    }
}

// Preserve Blood's App, Edit, Window and full-screen items. Only replace our own rows.
extern uint64_t blood_ui_post_event(uint64_t, uint64_t, uint64_t, int64_t, int64_t);

@interface GuttedMenuAction : NSObject <NSMenuItemValidation>
@property(nonatomic) uint64_t host;
@property(nonatomic) uint32_t token;
@property(nonatomic) BOOL available;
@end

@implementation GuttedMenuAction
- (BOOL)validateMenuItem:(NSMenuItem *)item {
    return self.available && window_for(self.host).isKeyWindow;
}
- (void)selectCommand:(id)sender {
    if (self.available && window_for(self.host).isKeyWindow)
        blood_ui_post_event(self.host, 11 /* EV_HOTKEY */, 0, self.token, 0);
}
@end

static uint64_t active_host, active_revision;
static uint32_t active_busy;
static const NSInteger workbench_tag = 0x475554;

static NSMenu *section_menu(NSString *name) {
    NSMenu *bar = NSApp.mainMenu;
    for (NSMenuItem *head in bar.itemArray) {
        if ([head.submenu.title isEqualToString:name]) return head.submenu;
    }
    NSInteger index = [name isEqualToString:@"File"] ? 1 : bar.numberOfItems - 1;
    NSMenuItem *head = [bar insertItemWithTitle:name action:nil keyEquivalent:@"" atIndex:index];
    head.submenu = [[NSMenu alloc] initWithTitle:name];
    return head.submenu;
}

uint32_t gutted_frame_begin_menu(uint64_t host, uint64_t revision, uint32_t busy) {
    @autoreleasepool {
        if (!window_for(host).isKeyWindow || !NSApp.mainMenu) return 0;
        if (active_host == host && active_revision == revision && active_busy == busy) return 0;
        active_host = host;
        active_revision = revision;
        active_busy = busy;
        for (NSMenuItem *head in NSApp.mainMenu.itemArray) {
            for (NSMenuItem *item in head.submenu.itemArray) {
                if (item.tag == workbench_tag) [head.submenu removeItem:item];
            }
        }
        return 1;
    }
}

static NSString *menu_text(const uint8_t *bytes, uint64_t length) {
    if (length == 0) return @"";
    return [[NSString alloc] initWithBytes:bytes length:length encoding:NSUTF8StringEncoding];
}

void gutted_frame_add_item(const uint8_t *group, uint64_t group_len, const uint8_t *label, uint64_t label_len,
                           const uint8_t *key, uint64_t key_len, uint32_t token, uint32_t flags) {
    @autoreleasepool {
        NSMenu *menu = section_menu(menu_text(group, group_len));
        if (menu.numberOfItems && ((flags & 4) || menu.itemArray.lastObject.tag != workbench_tag)) {
            NSMenuItem *separator = [NSMenuItem separatorItem];
            separator.tag = workbench_tag;
            [menu addItem:separator];
        }
        NSString *binding = menu_text(key, key_len);
        NSString *equivalent = @"";
        if ([binding isEqualToString:@"Cmd+P"]) equivalent = @"p";
        if ([binding isEqualToString:@"Cmd+Shift+P"]) equivalent = @"P";
        GuttedMenuAction *action = [GuttedMenuAction new];
        action.host = active_host;
        action.token = token;
        action.available = (flags & 1) != 0;
        NSMenuItem *item = [menu addItemWithTitle:menu_text(label, label_len)
                                          action:@selector(selectCommand:) keyEquivalent:equivalent];
        if ([equivalent isEqualToString:@"P"]) item.keyEquivalentModifierMask = NSEventModifierFlagCommand | NSEventModifierFlagShift;
        item.tag = workbench_tag;
        item.representedObject = action;
        item.target = action;
        item.enabled = action.available;
        item.state = (flags & 2) ? NSControlStateValueOn : NSControlStateValueOff;
        if (binding.length && !equivalent.length) item.toolTip = binding;
    }
}
