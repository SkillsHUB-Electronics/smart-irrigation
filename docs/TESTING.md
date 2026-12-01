# Hardware test checklist

Nothing here has been run on real hardware yet. Do the steps in order and keep the pump
disconnected until step 4. Set **Manual** on the Settings page, try each part on the **Test** page, and
switch back to **Auto** when finished.

- [ ] 1. Buck converter set and measured: 5.1 V. Fuse fitted.
- [ ] 2. `i2cdetect -y 1` shows `40`, `41`, `48`.
- [ ] 3. Dashboard shows the soil voltage and both INA219 values; compare with a multimeter.
- [ ] 4. Test page in Manual mode: pump ON makes the relay click; it goes off by itself after 10 s.
- [ ] 5. The relay stays off during Pi boot and after `Ctrl+C`.
- [ ] 6. Connect pump and sprinkler; check the load current stays within the INA219 range, also at start.
- [ ] 7. Calibrate the soil sensor (Settings tab: dry in air, wet in water up to the line).
- [ ] 8. RGB LED: Red, Green and Blue on the Test tab each light the matching colour.
- [ ] 9. Start camera shows a live picture, Take photo saves one, Stop camera turns it off.
- [ ] 10. Low battery: set "Stop below" to its maximum (13.0 V) with the battery under that value;
  pump and light must stop. Restore the setting afterwards.
- [ ] 11. Leave in auto mode with water for one hour and read the event list.
- [ ] 12. Leaf check: fill the dashed square with one tomato leaf, press Take Photo, and compare the
  result with your own judgement. Note wrong results ([how to measure](ai-model.md)).
