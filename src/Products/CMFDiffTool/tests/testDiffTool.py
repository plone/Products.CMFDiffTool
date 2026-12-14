#
# CMFDiffTool tests
#

from plone.app.testing import PLONE_INTEGRATION_TESTING
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from Products.CMFCore.utils import getToolByName
from Products.CMFDiffTool.CMFDiffTool import registerDiffType
from Products.CMFDiffTool.CMFDiffTool import unregisterDiffType
from Products.CMFDiffTool.testing import TEST_CONTENT_TYPE_ID
from Products.CMFDiffTool.tests.BaseTestCase import BaseDXTestCase
from unittest import TestCase
from zExceptions import BadRequest


class DummyDiff:
    meta_type = "Dummy Diff Type"


class DummyDiff2:
    meta_type = "Second Dummy Diff Type"


class TestDiffTool(TestCase):
    """Test the portal_diff tool"""

    layer = PLONE_INTEGRATION_TESTING

    def setUp(self):
        self.p_diff = getToolByName(self.layer["portal"], "portal_diff")
        # clear pt_diff registry
        self.p_diff._pt_diffs = {}

        # patch portal_types to list `Document` in the listContentTypes
        # a plausibility check is done in the `setDiffForPortalType` method
        # but we have no content registry
        portal_types = getToolByName(self.layer["portal"], "portal_types")
        self._old_listContentTypes = portal_types.listContentTypes
        portal_types.listContentTypes = lambda: ["Document"]
        registerDiffType(DummyDiff)

    def tearDown(self):
        portal_types = getToolByName(self.layer["portal"], "portal_types")
        portal_types.listContentTypes = self._old_listContentTypes

    def testInterface(self):
        """Ensure that tool instances implement the portal_diff interface"""
        from Products.CMFDiffTool.interfaces.portal_diff import portal_diff

        self.assertTrue(portal_diff.providedBy(self.p_diff))

    def testRegisterDiffType(self):
        """Test registration of Diff types"""
        unregisterDiffType(DummyDiff)
        self.assertNotIn("Dummy Diff Type", self.p_diff.listDiffTypes())
        registerDiffType(DummyDiff)
        self.assertIn("Dummy Diff Type", self.p_diff.listDiffTypes())

    def testSetDiff(self):
        """Test setDiffForPortalType() method"""
        d = {"field1": "TestDiff", "field2": "Dummy Diff Type"}
        self.p_diff.setDiffForPortalType("Document", d)
        self.assertEqual(self.p_diff.getDiffForPortalType("Document"), d)

    def testSetDiffReplaces(self):
        """Test that setDiffForPortalType() replaces old data"""
        d1 = {"field1": "TestDiff", "field2": "Dummy Diff Type"}
        d2 = {"field3": "Dummy Diff Type"}
        self.p_diff.setDiffForPortalType("Document", d1)
        self.p_diff.setDiffForPortalType("Document", d2)
        self.assertEqual(self.p_diff.getDiffForPortalType("Document"), d2)

    def testSingleSetDiffField(self):
        """Test setDiffField method"""
        self.p_diff.setDiffField("Document", "title", "Dummy Diff Type")
        self.assertEqual(
            self.p_diff.getDiffForPortalType("Document"), {"title": "Dummy Diff Type"}
        )

    def testMultipleSetDiffField(self):
        """
        Test setDiffField method adding a second field to one content type
        """
        self.p_diff.setDiffField("Document", "title", "Dummy Diff Type")
        self.p_diff.setDiffField("Document", "description", "Dummy Diff Type")
        d = {"title": "Dummy Diff Type", "description": "Dummy Diff Type"}
        self.assertEqual(self.p_diff.getDiffForPortalType("Document"), d)

    def testReplaceSetDiffField(self):
        """Test that setDiffField does a replace for existing fields"""
        registerDiffType(DummyDiff2)
        self.p_diff.setDiffField("Document", "title", "Dummy Diff Type")
        self.p_diff.setDiffField("Document", "title", "Second Dummy Diff Type")
        d = {"title": "Second Dummy Diff Type"}
        self.assertEqual(self.p_diff.getDiffForPortalType("Document"), d)
        unregisterDiffType(DummyDiff2)

    def testSetDiffFieldNameFailure(self):
        self.assertRaises(
            BadRequest, self.p_diff.setDiffField, "Bob", "title", "Dummy Diff Type"
        )

    def testSetDiffFieldBlankFieldFailure(self):
        self.assertRaises(
            BadRequest, self.p_diff.setDiffField, "Document", "", "Dummy Diff Type"
        )

    def testSetDiffFieldInvalidDiffFailure(self):
        self.assertRaises(
            BadRequest, self.p_diff.setDiffField, "Document", "title", "NoDiff"
        )

    def beforeTearDown(self):
        # Undo changes that don't get rolled back (i.e. module level changes)
        unregisterDiffType(DummyDiff)


class TestDiffToolSecurity(BaseDXTestCase):
    """Security of the portal_diff tool"""

    def setUp(self):
        super().setUp()
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.p_diff = getToolByName(self.portal, "portal_diff")
        self.p_diff._pt_diffs = {}

    def test_methods_require_manage_portal(self):
        from AccessControl import getSecurityManager
        from AccessControl.SecurityManagement import newSecurityManager
        from AccessControl.SecurityManagement import noSecurityManager
        from AccessControl.users import nobody
        from zExceptions import Unauthorized

        newSecurityManager(None, nobody)
        try:
            sm = getSecurityManager()
            for name in (
                "setDiffField",
                "manage_addDiffField",
                "manage_editDiffFields",
            ):
                with self.assertRaises(Unauthorized, msg=name):
                    sm.validate(
                        self.p_diff, self.p_diff, name, getattr(self.p_diff, name)
                    )
        finally:
            noSecurityManager()

    def test_set_diff_field_refuses_private_names(self):
        for name in ("__getattribute__", "_foo", "__class__"):
            with self.assertRaises(BadRequest, msg=name):
                self.p_diff.setDiffField(TEST_CONTENT_TYPE_ID, name, "Field Diff")
        self.assertEqual(self.p_diff.getDiffForPortalType(TEST_CONTENT_TYPE_ID), {})

    def test_set_diff_field_refuses_double_underscore_names(self):
        for name in ("manage_delObjects__roles__", "foo__bar"):
            with self.assertRaises(BadRequest, msg=name):
                self.p_diff.setDiffField(TEST_CONTENT_TYPE_ID, name, "Field Diff")
        self.assertEqual(self.p_diff.getDiffForPortalType(TEST_CONTENT_TYPE_ID), {})

    def test_compute_diff_refuses_methods_needing_arguments(self):
        # A method that cannot be called without arguments must not end up
        # in the diff, where restricted code could call it unchecked.
        self.p_diff.setDiffField(
            TEST_CONTENT_TYPE_ID, "unrestrictedTraverse", "Field Diff"
        )
        doc = self.portal[self.portal.invokeFactory(TEST_CONTENT_TYPE_ID, "doc")]
        with self.assertRaises(AttributeError):
            self.p_diff.computeDiff(doc, doc)

    def test_set_diff_field_refuses_non_string_names(self):
        with self.assertRaises(BadRequest):
            self.p_diff.setDiffField(TEST_CONTENT_TYPE_ID, 1, "Field Diff")

    def test_compute_diff_ignores_private_fields_already_stored(self):
        # A private field name stored by an older, unpatched version must not
        # hand out attributes: computing the diff refuses it.
        self.p_diff._pt_diffs = {
            TEST_CONTENT_TYPE_ID: {"__getattribute__": "Field Diff"}
        }
        doc = self.portal[self.portal.invokeFactory(TEST_CONTENT_TYPE_ID, "doc")]
        with self.assertRaises(AttributeError):
            self.p_diff.computeDiff(doc, doc)

    def test_compute_diff_still_works(self):
        self.p_diff.setDiffField(TEST_CONTENT_TYPE_ID, "title", "Field Diff")
        portal = self.portal
        one = portal[portal.invokeFactory(TEST_CONTENT_TYPE_ID, "one", title="Old")]
        two = portal[portal.invokeFactory(TEST_CONTENT_TYPE_ID, "two", title="New")]
        diff = self.p_diff.computeDiff(one, two)[0]
        self.assertEqual((diff.oldValue, diff.newValue), ("Old", "New"))
        self.assertFalse(diff.same)
