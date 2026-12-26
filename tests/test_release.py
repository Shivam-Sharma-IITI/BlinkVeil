"""Known defects. These are development cases, outside the fresh evaluation."""
import unittest
from context_model import contextual, inline_code, classify
from engine import _match

class AccessTests(unittest.TestCase):
    def test_inline(self):
        for text in ["Your one-time code is 819-523", "OTP: 819523", "819523 is your verification code",
                     "Sign-in code ８１９５２３", "Use your two-factor code: 819523"]:
            self.assertEqual(_match(text, []), ("otp","819523"), text)
    def test_numbers_are_not_enough(self):
        for text in ["Order 456789","Postal code: 12345","Version 3456","123456","Ticket number 456789",
                     "sign-in code 123", "OTP 123456789", "code review 2026", "Colour code: 111111"]:
            self.assertIsNone(inline_code(text),text)
    def test_label_geometry(self):
        label=(100,11,268,41,"Your sign-in code",.90)
        whole=(110,67,220,98,"819 523",.85)
        left=(79,66,128,96,"819",.89)
        right=(148,66,197,96,"523",.87)
        self.assertEqual(contextual([label,whole]),{1:'otp'})
        self.assertEqual(contextual([label,right,left]),{1:'otp',2:'otp'})
        self.assertEqual(contextual([label,(300,11,400,41,"8721",.90)]),{1:'otp'})
        self.assertFalse(contextual([label,(105,260,212,298,"456789",.92)]))
        self.assertFalse(contextual([label,(111,49,176,71,"Next",.96)]))
        self.assertFalse(contextual([label,(111,49,176,71,"123456",.16)]))
    def test_helpdesk_instructions(self):
        self.assertIsNone(classify("Please update my delivery address."))
        self.assertFalse(contextual([(45,195,389,220,'Please update my delivery address.',.9),
                                     (45,264,127,285,'Reply to',.98)]))
        self.assertEqual(contextual([(45,195,210,220,'Delivery address',.9),
                                     (45,264,290,285,'71 Example Way',.98)]),{1:'address'})