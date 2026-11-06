#import "PreferencesController.h"

@implementation PreferencesController

- (IBAction)toggleLaunch:(id)sender {
    // register / unregister the login item
}

- (IBAction)languageChanged:(id)sender {
    // switch the UI language
}

- (IBAction)intervalChanged:(id)sender {
    // update the refresh interval
}

- (IBAction)closePreferences:(id)sender {
    [self.window close];
}

@end
