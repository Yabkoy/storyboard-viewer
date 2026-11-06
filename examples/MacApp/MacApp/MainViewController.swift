import Cocoa

class MainViewController: NSViewController {

    // MARK: - Outlets

    @IBOutlet weak var loginField: NSTextField!
    @IBOutlet weak var loginButton: NSButton!

    override func viewDidLoad() {
        super.viewDidLoad()
    }

    // MARK: - Actions

    @IBAction func loginTapped(_ sender: Any) {
        performSegue(withIdentifier: "toHome", sender: self)
    }

    @IBAction func rememberToggled(_ sender: NSButton) {
        UserDefaults.standard.set(sender.state == .on, forKey: "remember")
    }

    @IBAction func languageChanged(_ sender: NSPopUpButton) {
        // switch the UI language
    }
}
