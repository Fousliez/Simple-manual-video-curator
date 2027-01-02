import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QColor, QDropEvent, QFocusEvent, QImage, QShortcut
from PySide6.QtMultimedia import QVideoFrame
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

import main
import state

app = QApplication.instance() or QApplication([])


class UITest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.w = main.VidCurator()
        self.w.folder = self.root
        self.w.files = [self.touch("a.mp4"), self.touch("b.mp4")]
        self.w.marks = {}
        self.w.index = 0
        self.w.mode = "videos"
        patch.object(self.w, "load").start()
        patch.object(self.w, "_confirm_finish", return_value=True).start()
        patch.object(self.w, "_show_finish_summary").start()
        patch.object(QMessageBox, "information").start()
        patch.object(QMessageBox, "critical").start()
        self.addCleanup(patch.stopall)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.w.close)

    def touch(self, name):
        path = self.root / name
        path.write_bytes(b"x")
        return path

    def image(self, name):
        path = self.root / name
        QImage(8, 6, QImage.Format_RGB32).save(str(path))
        return path

    def test_shortcuts_do_not_auto_repeat(self):
        shortcuts = self.w.findChildren(QShortcut)
        self.assertTrue(shortcuts)
        for shortcut in shortcuts:
            self.assertFalse(shortcut.autoRepeat(), shortcut.key().toString())

    def test_human_size(self):
        self.assertEqual(main.human_size(0), "0 B")
        self.assertEqual(main.human_size(1536), "1.5 KB")

    def test_undo_restores_previous_mark(self):
        self.w.mark(0)
        self.assertEqual(self.w.marks[self.w.files[0]], "accepted")
        self.assertEqual(self.w.index, 1)
        self.w.undo()
        self.assertNotIn(self.w.files[0], self.w.marks)
        self.assertEqual(self.w.index, 0)

    def test_open_folder_resumes_at_first_unmarked(self):
        state.save(
            self.root,
            {
                "buckets": state.DEFAULT_BUCKETS,
                "marks": {"a.mp4": "accepted"},
                "ignored": [],
                "recursive": False,
            },
        )
        with patch.object(main.QFileDialog, "getExistingDirectory", return_value=str(self.root)):
            self.w.open_folder()
        self.assertEqual(self.w.index, 1)
        self.assertEqual(self.w.marks[self.root / "a.mp4"], "accepted")

    def test_parse_buckets_keeps_ids_and_rejects_duplicate_folders(self):
        buckets, folders = self.w._parse_buckets([("accepted", "Keep", "keep")])
        self.assertEqual(buckets, [{"id": "accepted", "label": "Keep", "folder": "keep"}])
        self.assertEqual(folders, {"keep"})
        with self.assertRaises(ValueError):
            self.w._parse_buckets([(None, "A", "x"), (None, "B", "x")])

    def test_finish_moves_marked_files(self):
        self.w.marks = {self.w.files[0]: "accepted", self.w.files[1]: "declined"}
        self.w.finish()
        self.assertTrue((self.root / "accepted" / "a.mp4").exists())
        self.assertTrue((self.root / "declined" / "b.mp4").exists())
        self.assertEqual(self.w.files, [])

    def test_finish_moves_to_three_buckets(self):
        third = self.touch("c.mp4")
        self.w.files.append(third)
        self.w.buckets = [
            {"id": "accepted", "label": "Keep", "folder": "keep"},
            {"id": "maybe", "label": "Maybe", "folder": "maybe"},
            {"id": "declined", "label": "Drop", "folder": "drop"},
        ]
        self.w.marks = {self.w.files[0]: "accepted", third: "maybe"}
        self.w.finish()
        self.assertTrue((self.root / "keep" / "a.mp4").exists())
        self.assertTrue((self.root / "maybe" / "c.mp4").exists())
        self.w._show_finish_summary.assert_called_once_with(
            "Počet přesunutých souborů: 2.", self.root
        )

    def test_finish_summary_buttons_open_only_the_reviewed_folder(self):
        for button_text in ("OK", "Otevřít složku"):
            with self.subTest(button=button_text):
                def click_button(dialog):
                    buttons = dialog.layout().itemAt(1).layout()
                    ok = buttons.itemAt(1).widget()
                    open_folder = buttons.itemAt(2).widget()
                    self.assertEqual(ok.text(), "OK")
                    self.assertEqual(open_folder.text(), "Otevřít složku")
                    self.assertTrue(ok.isDefault())
                    (ok if button_text == "OK" else open_folder).click()
                    return dialog.result()

                with patch.object(main.QDialog, "exec", click_button), patch.object(
                    main.QDesktopServices, "openUrl", return_value=True
                ) as open_url:
                    # Even if the active folder changes, use the completed review's folder.
                    self.w.folder = self.root / "keep"
                    main.VidCurator._show_finish_summary(self.w, "Hotovo", self.root)
                    if button_text == "OK":
                        open_url.assert_not_called()
                    else:
                        open_url.assert_called_once_with(QUrl.fromLocalFile(str(self.root.resolve())))

    def test_finish_retries_locked_file(self):
        path = self.w.files[0]
        self.w.marks = {path: "accepted"}
        original = self.w._move_jobs
        calls = []

        def flaky(jobs):
            calls.append(jobs)
            if len(calls) == 1:
                return [], [(p, d, "locked") for p, d in jobs]
            return original(jobs)

        with patch("main.wait"), patch.object(self.w, "_move_jobs", side_effect=flaky):
            self.w.finish()
        self.assertEqual(len(calls), 2)
        self.assertTrue((self.root / "accepted" / "a.mp4").exists())

    def test_failed_move_keeps_mark(self):
        path = self.w.files[0]
        self.w.marks = {path: "accepted"}
        with patch("main.wait"), patch.object(
            self.w, "_move_jobs", return_value=([], [(path, "accepted", "locked")])
        ):
            self.w.finish()
        self.assertEqual(self.w.marks, {path: "accepted"})
        self.assertTrue(path.exists())

    def test_open_mixed_prompts_once_and_remembers(self):
        photo = self.image("p.png")
        with patch.object(self.w, "_prompt_mode", return_value="photos") as prompt:
            self.w.open_path(self.root)
        prompt.assert_called_once_with(2, 1)
        self.assertEqual(self.w.mode, "photos")
        self.assertEqual(self.w.files, [photo])
        self.assertEqual(state.load(self.root)["mode"], "photos")

        with patch.object(self.w, "_prompt_mode") as prompt:
            self.w.open_path(self.root)
        prompt.assert_not_called()
        self.assertEqual(self.w.mode, "photos")

    def test_photo_load_shows_photo_and_details(self):
        photo = self.image("p.png")
        self.w.mode = "photos"
        self.w.files = [photo]
        self.w.index = 0
        self.w._apply_mode()
        main.VidCurator.load(self.w)
        self.assertEqual(self.w.stage.currentWidget(), self.w.photo)
        self.assertEqual(self.w._photo_size.width(), 8)
        self.assertIn("8x6", self.w.details_label.text())
        self.assertFalse(self.w.play_btn.isEnabled())
        self.assertTrue(self.w.prev_btn.isEnabled())

    def test_both_mode_disables_controls_for_photo(self):
        photo = self.image("p.png")
        self.w.mode = "both"
        self.w.files = [photo, self.w.files[0]]
        self.w.index = 0
        main.VidCurator.load(self.w)
        self.assertFalse(self.w.play_btn.isEnabled())
        self.assertFalse(self.w.volume.isEnabled())
        self.w.index = 1
        with patch.object(self.w.player, "setSource"):
            main.VidCurator.load(self.w, autoplay=False)
        self.assertTrue(self.w.play_btn.isEnabled())
        self.assertTrue(self.w.volume.isEnabled())

    def test_finish_moves_photos(self):
        photo = self.image("p.png")
        self.w.mode = "photos"
        self.w.files = [photo]
        self.w.marks = {photo: "accepted"}
        self.w.finish()
        self.assertTrue((self.root / "accepted" / "p.png").exists())

    def test_finish_keeps_marks_from_other_mode(self):
        video = self.w.files[0]
        photo = self.image("p.png")
        self.w._videos = list(self.w.files)
        self.w._photos = [photo]
        self.w.mode = "photos"
        self.w.files = [photo]
        self.w.marks = {video: "accepted", photo: "accepted"}
        self.w.finish()
        self.assertTrue((self.root / "accepted" / "p.png").exists())
        self.assertTrue(video.exists())
        self.assertEqual(self.w.marks[video], "accepted")
        self.assertEqual(state.load(self.root)["marks"], {"a.mp4": "accepted"})

    def test_counts_escape_bucket_labels(self):
        self.w.buckets = [{"id": "x", "label": "<b>Pwn</b>", "folder": "x"}]
        self.w._update_counts()
        self.assertIn("&lt;b&gt;Pwn&lt;/b&gt;", self.w.counts.text())
        self.assertNotIn("<b>Pwn</b>", self.w.counts.text())
        self.assertEqual(self.w.counts.textFormat(), Qt.RichText)
        self.assertEqual(self.w.decision_note.textFormat(), Qt.PlainText)

    def test_mode_switch_to_both(self):
        photo = self.image("p.png")
        self.w._videos = list(self.w.files)
        self.w._photos = [photo]
        self.w.mode_combo.blockSignals(True)
        self.w.mode_combo.setCurrentIndex(2)
        self.w.mode_combo.blockSignals(False)
        self.w._change_mode(2)
        self.assertEqual(self.w.mode, "both")
        self.assertEqual(self.w.files, sorted(self.w._videos + [photo]))
        self.assertEqual(state.load(self.root)["mode"], "both")

    def test_notes_are_saved_per_item(self):
        first = self.image("a.png")
        second = self.image("b.png")
        state.save_note(first, "first note")
        self.w.mode = "photos"
        self.w._photos = [first, second]
        self.w.files = [first, second]
        self.w.notes = {first: "first note"}
        main.VidCurator.load(self.w)
        self.assertEqual(self.w.note_edit.toPlainText(), "first note")

        self.w.note_edit.setPlainText("changed")
        self.w._flush_note()
        self.assertEqual(state.load_note(first), "changed")

        self.w.index = 1
        main.VidCurator.load(self.w, autoplay=False)
        self.assertEqual(self.w.note_edit.toPlainText(), "")
        self.w.note_edit.setPlainText("second note")
        self.w._flush_note()

        self.w.index = 0
        main.VidCurator.load(self.w, autoplay=False)
        self.assertEqual(self.w.note_edit.toPlainText(), "changed")
        self.assertEqual(state.load_note(second), "second note")

    def test_edit_mode_moves_preview_and_controls(self):
        self.w.edit_btn.setEnabled(True)
        with patch.object(self.w, "showMaximized"), patch.object(self.w, "showNormal"):
            self.w.edit_btn.setChecked(True)
            self.assertEqual(self.w.body_splitter.orientation(), Qt.Horizontal)
            self.assertIs(self.w.stage_header_widget.parentWidget(), self.w.controls_panel)
            self.assertGreater(
                self.w.preview_panel.maximumWidth(),
                self.w.preview_panel.minimumWidth(),
            )

            self.w.edit_btn.setChecked(False)
        self.assertEqual(self.w.body_splitter.orientation(), Qt.Vertical)
        self.assertIs(self.w.stage_header_widget.parentWidget(), self.w.preview_panel)

    def test_edit_preview_is_resizable_and_controls_adapt(self):
        self.w.resize(1400, 900)
        self.w.show()
        self.addCleanup(self.w.hide)
        app.processEvents()
        self.w.edit_btn.setEnabled(True)
        with patch.object(self.w, "showMaximized"), patch.object(self.w, "showNormal"):
            self.w.edit_btn.setChecked(True)
            app.processEvents()
            sizes = self.w.body_splitter.sizes()
            total = sum(sizes)
            self.assertGreater(sizes[0], 0)
            self.assertGreater(sizes[1], 0)
            self.assertAlmostEqual(sizes[0] / total, 0.25, delta=0.1)

            self.w.body_splitter.setSizes([500, max(1, total - 500)])
            app.processEvents()
            self.assertEqual(self.w.body_splitter.sizes()[0], 500)
            controls_before = self.w.controls_panel.width()
            self.w.resize(1600, 900)
            app.processEvents()
            self.assertGreater(self.w.controls_panel.width(), controls_before)

            self.w.edit_btn.setChecked(False)

    def test_edit_mode_restores_geometry(self):
        self.w.edit_btn.setEnabled(True)
        geometry = self.w.geometry()
        with patch.object(self.w, "isMaximized", return_value=False), patch.object(
            self.w, "showMaximized"
        ), patch.object(self.w, "showNormal"), patch.object(
            self.w, "setGeometry"
        ) as set_geometry:
            self.w.edit_btn.setChecked(True)
            self.w.edit_btn.setChecked(False)
        set_geometry.assert_called_once_with(geometry)

    def test_edit_mode_turns_off_when_queue_is_empty(self):
        self.w.edit_btn.setEnabled(True)
        with patch.object(self.w, "showMaximized"), patch.object(self.w, "showNormal"):
            self.w.edit_btn.setChecked(True)
            self.w.files = []
            main.VidCurator.load(self.w)
        self.assertFalse(self.w.edit_btn.isChecked())
        self.assertFalse(self.w.edit_btn.isEnabled())
        self.assertEqual(self.w.body_splitter.orientation(), Qt.Vertical)

    def test_note_typing_does_not_mark(self):
        photo = self.image("p.png")
        self.w.mode = "photos"
        self.w._photos = [photo]
        self.w.files = [photo]
        main.VidCurator.load(self.w)
        self.w.show()
        self.addCleanup(self.w.hide)
        app.processEvents()
        self.w.note_edit.setFocus()
        app.processEvents()
        QTest.keyClick(self.w.note_edit, Qt.Key_W)
        app.processEvents()
        self.assertEqual(self.w.marks, {})
        self.assertIn("w", self.w.note_edit.toPlainText())

    def test_note_focus_out_saves(self):
        photo = self.image("p.png")
        self.w._note_path = photo
        self.w.note_edit.setPlainText("saved on blur")
        self.w.eventFilter(self.w.note_edit, QFocusEvent(QEvent.FocusOut))
        self.assertEqual(state.load_note(photo), "saved on blur")

    def test_finish_moves_note_with_photo(self):
        photo = self.image("p.png")
        state.save_note(photo, "keep me")
        self.w.mode = "photos"
        self.w.files = [photo]
        self.w.notes = {photo: "keep me"}
        self.w.marks = {photo: "accepted"}
        self.w.finish()
        target = self.root / "accepted" / "p.png"
        self.assertEqual(state.load_note(target), "keep me")
        self.assertFalse(state.note_path(photo).exists())

    def test_failed_finish_keeps_note(self):
        photo = self.image("p.png")
        state.save_note(photo, "keep me")
        self.w.mode = "photos"
        self.w.files = [photo]
        self.w.notes = {photo: "keep me"}
        self.w.marks = {photo: "accepted"}
        with patch("main.wait"), patch.object(
            self.w, "_move_jobs", return_value=([], [(photo, "accepted", "locked")])
        ):
            self.w.finish()
        self.assertEqual(state.load_note(photo), "keep me")

    def test_unreadable_photo_shows_error(self):
        bad = self.touch("bad.jpg")
        self.w.mode = "photos"
        self.w.files = [bad]
        self.w.index = 0
        main.VidCurator.load(self.w)
        self.assertIn("Nelze otevřít", self.w.photo.text())
        self.assertIsNone(self.w._photo_size)

    def test_unreadable_raw_shows_error(self):
        bad = self.touch("bad.dng")
        self.w.mode = "photos"
        self.w.files = [bad]
        self.w.index = 0
        main.VidCurator.load(self.w)
        self.assertIn("Nelze otevřít", self.w.photo.text())
        self.assertIsNone(self.w._photo_size)

    def test_open_mixed_counts_raw_as_photo(self):
        raw = self.touch("p.dng")
        with patch.object(self.w, "_prompt_mode", return_value="photos") as prompt:
            self.w.open_path(self.root)
        prompt.assert_called_once_with(2, 1)
        self.assertEqual(self.w.files, [raw])

    def test_drop_folder_opens_it(self):
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(self.root))])
        event = QDropEvent(
            QPointF(0, 0), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier
        )
        with patch.object(self.w, "open_path") as open_path:
            self.w.dropEvent(event)
        open_path.assert_called_once_with(self.root)


    def test_fullscreen_renders_current_frame_and_exits(self):
        app.installEventFilter(self.w)
        self.addCleanup(app.removeEventFilter, self.w)
        self.w.show()
        QTest.qWait(20)
        image = QImage(100, 50, QImage.Format_RGB32)
        image.fill(QColor("red"))
        self.w.video.videoSink().setVideoFrame(QVideoFrame(image))
        QTest.mouseDClick(self.w.video, Qt.LeftButton)
        QTest.qWait(30)
        host = self.w._fs_host
        self.assertIsNotNone(host)
        self.assertTrue(host.isVisible())
        screen = host.grab().toImage()
        self.assertGreater(screen.pixelColor(screen.width() // 2, screen.height() // 2).red(), 200)
        self.assertIs(self.w.player.videoOutput(), self.w.video)
        QTest.mouseDClick(host, Qt.LeftButton)
        self.assertIsNone(self.w._fs_host)
        QTest.mouseDClick(self.w.video, Qt.LeftButton)
        QTest.keyClick(self.w._fs_host, Qt.Key_Escape)
        self.assertIsNone(self.w._fs_host)
        self.assertTrue(self.w.video.isVisible())

    def test_drag_categories_moves_gap_and_saves_without_marking(self):
        self.w.buckets += [dict(id=f"x{i}", label=f"Test {i}", folder=f"test{i}") for i in range(5)]
        self.w._build_bucket_buttons()
        self.w._update_counts()
        self.w.show()
        QTest.qWait(20)
        source, target = self.w.bucket_buttons[:2]
        old_geometry = target.geometry()
        with patch.object(self.w, "mark") as mark:
            QTest.mousePress(source, Qt.LeftButton, pos=source.rect().center())
            destination = target.mapToGlobal(QPoint(target.width() - 3, target.height() // 2))
            QTest.mouseMove(source, source.mapFromGlobal(destination))
            self.assertIs(self.w.bucket_buttons[1], source)
            self.assertNotEqual(target.geometry(), old_geometry)
            QTest.mouseRelease(source, Qt.LeftButton, pos=source.rect().center())
            mark.assert_not_called()
        self.assertEqual(self.w.buckets[1]["id"], source.bucket_id)
        self.assertEqual(state.load(self.root)["buckets"][1]["id"], source.bucket_id)

    def test_drag_categories_between_rows(self):
        self.w.buckets += [dict(id=f"x{i}", label=f"Test {i}", folder=f"test{i}") for i in range(7)]
        self.w._build_bucket_buttons()
        self.w._update_counts()
        self.w.show()
        QTest.qWait(20)
        source = self.w.bucket_buttons[0]
        target = next(b for b in self.w.bucket_buttons if b.y() > 0)
        with patch.object(self.w, "mark") as mark:
            QTest.mousePress(source, Qt.LeftButton, pos=source.rect().center())
            destination = target.mapToGlobal(QPoint(target.width() - 3, target.height() // 2))
            QTest.mouseMove(source, source.mapFromGlobal(destination))
            self.assertGreater(source.y(), 0)
            QTest.mouseRelease(source, Qt.LeftButton, pos=source.rect().center())
            mark.assert_not_called()
        self.assertEqual(self.w.buckets.index(next(b for b in self.w.buckets if b["id"] == source.bucket_id)), self.w.bucket_buttons.index(source))


if __name__ == "__main__":
    unittest.main()

