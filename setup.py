from pathlib import Path
from setuptools import find_packages
from setuptools import setup

version = "4.0.7.dev0"

long_description = (
    f"{Path('README.rst').read_text()}\n{Path('CHANGES.rst').read_text()}"
)

setup(
    name="Products.CMFDiffTool",
    version=version,
    description="Diff tool for Plone",
    long_description=long_description,
    long_description_content_type="text/x-rst",
    # Get more strings from
    # https://pypi.org/classifiers/
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Framework :: Plone",
        "Framework :: Plone :: 6.0",
        "Framework :: Plone :: 6.1",
        "Framework :: Plone :: Core",
        "Topic :: Internet :: WWW/HTTP",
    ],
    keywords="Diff Plone",
    author="Brent Hendricks",
    author_email="plone-developers@lists.sourceforge.net",
    project_urls={"Source": "https://github.com/plone/Products.CMFDiffTool"},
    license_expression="GPL-2.0-or-later",
    packages=find_packages("src"),
    namespace_packages=["Products"],
    package_dir={"": "src"},
    include_package_data=True,
    zip_safe=False,
    extras_require=dict(
        test=[
            "plone.app.testing",
            "plone.namedfile",
            "plone.app.contenttypes[test]",
            "zope.intid",
        ]
    ),
    python_requires=">=3.9",
    install_requires=[
        "Products.GenericSetup",
        "Products.PortalTransforms",
        "Zope",
        "setuptools",
        "plone.base",
        "z3c.relationfield",
    ],
    entry_points="""
    [z3c.autoinclude.plugin]
    target = plone
    """,
)
