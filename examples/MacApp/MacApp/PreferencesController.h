#import <Cocoa/Cocoa.h>

@interface PreferencesController : NSWindowController

@property (weak) IBOutlet NSButton *launchCheckbox;
@property (weak) IBOutlet NSPopUpButton *languagePopup;
@property (weak) IBOutlet NSSlider *intervalSlider;

- (IBAction)toggleLaunch:(id)sender;
- (IBAction)languageChanged:(id)sender;

@end
