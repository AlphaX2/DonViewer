#!/usr/bin/python3

# main.py
#
# Copyright 2026 Gabriel.Berkigt
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: GPL-3.0-or-later

import sys
import zipfile
import xml.etree.ElementTree as XML

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gdk", "4.0")

from gi.repository import Gio, Gdk, Gtk, GLib, Adw

# translation related import
import gettext

DOMAIN = "io.github.alphax2.donviewer"
LOCALE_DIR = "/app/share/locale"

gettext.bindtextdomain(DOMAIN, LOCALE_DIR)
gettext.textdomain(DOMAIN)
tr = gettext.gettext


class DonViewerApp(Adw.Application):
    def __init__(self, **kwargs):
        super().__init__(
                    application_id="io.github.alphax2.donviewer",
                    flags=Gio.ApplicationFlags.HANDLES_OPEN,
                    **kwargs,
                    )
        self.win = None
        self.connect("activate", self.on_activate)
        self.connect("open", self.on_app_open)

    def on_activate(self, app):
        self.get_or_create_window().present()

    def get_or_create_window(self):
        if self.win == None:
            self.win = DonViewerAppWindow(application=self)
        return self.win

    def on_app_open(self, app, files, n_files, hint):
        win = self.get_or_create_window()
        win.present()

        if n_files == 0:
            return

        donv_path = files[0].get_path()
        if donv_path is None:
            print(tr("File or path was not found."))
            return

        win.read_donv(donv_path)


class DonViewerAppWindow(Adw.ApplicationWindow):
    """
    This class creates the main window and all necessary widget elements.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.set_default_size(800, 600)

        # Main application view is a SplitView
        self.splitview = Adw.OverlaySplitView()

        # Sidebar Elements ----------------------------------------------------
        self.sidebar_toolbar = Adw.ToolbarView()
        self.sidebar_header = Adw.HeaderBar()
        self.sidebar_toolbar.add_top_bar(self.sidebar_header)

        # create action for about menu
        open_action = Gio.SimpleAction.new("open", None)
        open_action.connect("activate", self.on_open)
        self.add_action(open_action)

        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self.on_about)
        self.add_action(about_action)

        # create menu for the menu button
        menu = Gio.Menu.new()
        menu.append(tr("Open File..."), "win.open")
        menu.append(tr("About DonViewer"), "win.about")

        menu_popover = Gtk.PopoverMenu()
        menu_popover.set_menu_model(menu)

        # create menu button with popover menu
        self.menu_button = Gtk.MenuButton()
        self.menu_button.set_icon_name("open-menu-symbolic")
        self.menu_button.set_popover(menu_popover)
        self.sidebar_header.pack_end(self.menu_button)

        # File dialog and donv file filter
        self.open_file_dialog = Gtk.FileDialog()
        self.open_file_dialog.set_title(tr("Select File"))

        donv_filter = Gtk.FileFilter()
        donv_filter.set_name("Digitale Tafel")
        donv_filter.add_suffix("donv")

        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(donv_filter)

        self.open_file_dialog.set_filters(filters)
        self.open_file_dialog.set_default_filter(donv_filter)

        # create about dialog
        self.about = Adw.AboutDialog()
        self.about.set_application_name("DonViewer")
        self.about.set_application_icon("io.github.alphax2.donviewer")
        self.about.set_version("1.1.2")
        self.about.set_support_url("https://github.com/AlphaX2/DonViewer")
        self.about.set_issue_url("https://github.com/AlphaX2/DonViewer/issues")
        self.about.set_comments(tr("DonViewer is a simple application to open, display and browse *.donv files created with the 'Digitale Tafel' applications on Windows (DYFZ-Board) and also Android, as used by heinekingmedia and maybe other brands for digital whiteboards used in schools."))
        self.about.set_developers(["AlphaX2 <alphax2-dev@mailbox.org>"])
        self.about.set_license_type(Gtk.License.GPL_3_0)

        # create a section for the sidebar
        self.sidebar_widget = Adw.Sidebar()
        self.sidebar_widget.connect("activated", self.sidebar_item_clicked)
        self.pics_section = Adw.SidebarSection()
        self.sidebar_widget.append(self.pics_section)

        self.sidebar_title_widget = Adw.WindowTitle()
        self.sidebar_title_widget.set_title(tr("Pages"))

        self.sidebar_header.set_title_widget(self.sidebar_title_widget)

        self.sidebar_toolbar.set_content(self.sidebar_widget)

        # Content Elements ----------------------------------------------------
        self.content_toolbar = Adw.ToolbarView()
        self.content_header = Adw.HeaderBar()
        self.content_header.set_show_end_title_buttons(True)
        self.content_toolbar.add_top_bar(self.content_header)

        self.collapse_button = Gtk.Button().new_from_icon_name(
                                                    "sidebar-show-symbolic")
        self.collapse_button.connect("clicked", self.toggle_sidebar)
        self.content_header.pack_start(self.collapse_button)

        self.title_widget = Adw.WindowTitle()
        self.title_widget.set_title("DonViewer")

        self.content_header.set_title_widget(self.title_widget)

        self.carousel_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6
        )
        self.pic_carousel = Adw.Carousel()
        self.pic_carousel_lines = Adw.CarouselIndicatorDots()
        self.pic_carousel_lines.set_carousel(self.pic_carousel)

        # create a carousel for the content page
        self.carousel_box.append(self.pic_carousel)
        self.carousel_box.append(self.pic_carousel_lines)
        self.content_toolbar.set_content(self.carousel_box)

        self.splitview.set_sidebar(self.sidebar_toolbar)
        self.splitview.set_content(self.content_toolbar)

        self.set_content(self.splitview)

    # Methods -----------------------------------------------------------------
    def toggle_sidebar(self, button):
        """ This function toggles the sidebar - show or collapse. """
        self.splitview.set_show_sidebar(
            not self.splitview.get_show_sidebar()
        )


    def sidebar_item_clicked(self, sidebar, index):
        """ This function reacts to the selection of the sidebar entries."""
        page = self.pic_carousel.get_nth_page(index)
        self.pic_carousel.scroll_to(page, animate=True)


    def on_about(self, action, params):
        """ This function shows the About dialog."""
        self.about.present()


    def on_open(self, action, params):
        """ This function opens the file dialog for file selection."""
        self.open_file_dialog.open(self, None, self.open_file_response)


    def open_file_response(self, dialog, response):
        """ This function reacts to the file selection or dialog abortion."""
        try:
            selected_file = dialog.open_finish(response)
        except GLib.GError:
            print(tr("Dialog was canceled by the user."))
            return

        donv_path = selected_file.get_path()
        self.read_donv(donv_path)


    def clear_carousel_and_sidebar(self):
        """ This function removes all elements from the carousel widget and the sidebar."""
        # clear carousel widget, if there was a file loaded already
        while self.pic_carousel.get_n_pages() > 0:
            page = self.pic_carousel.get_nth_page(0)
            self.pic_carousel.remove(page)

        # clear sidebar elements, if there was a file loaded already
        self.pics_section.remove_all()


    def read_donv(self, donv_path):
        """ 
        This function reads the *.donv file and starts loading depending on the type.
        
        There are three different known types of ".*donv" files. The Windows 
        application creates files with 'DrawingPages' - xml files holding all the 
        handwritten stuff encoded in Microsoft ISF format (see: https://download.
        microsoft.com/download/0/B/E/0BE8BDD7-E5E8-422A-ABFD-4342ED7AD886/
        InkSerializedFormat(ISF)Specification.pdf).
                
        The Windows donv-files contain also PNG pictures, these are shown in 
        DonViewer. The donv files root contains folders named pages, thumbnails, 
        media. The shown PNG files are found in thumbnails/<name>_HQ.png
                
        There are also atleast two different types of *.donv-files created by the 
        Android-apps, depending on the type/version of the whiteboard. It seems that
        these Android files only contain PNG files and no actually encoded data of 
        the handwritten parts.
                
        Both Android versions can be differentiated by there folder structure. The 
        variant used on older boards are just containing <filename>/all/... and
        <filename>/nail/... and also a config file (XML). The <filename> is the 
        original name the file was saved for the first time (a time and date string 
        in the most cases. The more recent variant uses a more complex structure but
        all folders are found under <filename>/tmp/...
                
        In the older version the high quality pictures can be found under:
        <filename>/all/under or <filename>/all/tmp
                
        The new version offers the pictures under:
        <filename>/tmp/whole
        """
        
        # clear old data
        self.clear_carousel_and_sidebar()

        # get and set the filename of the *.donv file
        file_name = donv_path.split("/")[-1]
        self.title_widget.set_subtitle(file_name)

        # load new data from *.donv file
        with zipfile.ZipFile(donv_path, "r") as self.donv_file:
        
            # Get the folders inside the donv file from the filename, because 
            # one folder means that the file should be a Android *.donv file,
            # because the root folder is named after the original file name.
        
            donv_folders = []
            
            for f in self.donv_file.filelist:
                if not f.filename.split("/")[0] in donv_folders:
                    donv_folders.append(f.filename.split("/")[0])
            
            # *.donv file from Windows
            if len(donv_folders) > 1 and "pages" in donv_folders:
                self.load_windows_donv_file()
            else: # *.donv file from Android
                self.load_android_donv_file(donv_folders[0])  
    
    
    def load_android_donv_file(self, original_name):
        """ 
        This function extracts the high quality picture paths from the Android 
        *.donv files (old and new) and create entries at the sidebar. The 
        pictures list is afterwards passed to 'load_pictures_in_carousel()' to 
        actually load the pictures and send them to the carousel widget.
        
        Args:
        original_name (str): Name of the root folder of the Android *.donv file. 
        """
        HQ_pics = []
        
        for f in self.donv_file.filelist:
            # old android version
            if f.filename.startswith(original_name+"/all/under") and f.filename.endswith(".png"):
                HQ_pics.append(f.filename)
            
            # recent android version
            elif f.filename.startswith(original_name+"/tmp/whole/") and f.filename.endswith(".png"):
                HQ_pics.append(f.filename)

        # fill sidebar section with pages
        for index, p in enumerate(HQ_pics):
            section_item = Adw.SidebarItem(title=tr("Page ")+str(index+1))
            self.pics_section.append(section_item)

        self.load_pictures_in_carousel(HQ_pics)
            

    def load_windows_donv_file(self):
        """ 
        This function extracts the high quality picture paths from the Windows 
        *.donv files and create entries at the sidebar. The sidebar entries are
        differentiated (handwritten/image) by there icon.
        
        The pictures list is afterwards passed to 'load_pictures_in_carousel()' 
        to actually load the pictures and send them to the caorusel widget.
        """
        # fill sidebar section with pages, use different icons for screenshots 
        # and handwritten pages - this can be differentiated by the XML data.
        for index, xml in enumerate(self.donv_file.filelist):
            if xml.filename.startswith("pages/DrawingPaper_"):
                xml_data = self.donv_file.read(xml)
                root = XML.fromstring(xml_data)
                background = root.find(".//DrawingPaper/Background")

                # get the type of the Page (Screenshot means plain picture)
                # while "Color" means something written by hand.
                if background.text:
                    bg_type = XML.fromstring(background.text.strip())
                    bg_type = bg_type.get("Type", "")

                    # create an entry in the sidebar with coresponding icon
                    section_item = Adw.SidebarItem(
                            title=tr("Page ")+str(index),
                            icon_name="applications-graphics-symbolic")

                    if bg_type == "ScreenShot":
                        section_item.set_icon_name("folder-pictures-symbolic")

                    self.pics_section.append(section_item)

        HQ_pics = []
        # find pictures in the donv file
        for f in self.donv_file.filelist:
            if f.filename.startswith("thumbnails") and f.filename.endswith("_HQ.png"):
                HQ_pics.append(f.filename)
                
        self.load_pictures_in_carousel(HQ_pics)


    def load_pictures_in_carousel(self, HQ_pics):
        """
        This function actually loads the pictures from the *.donv file, create 
        a widget for each picture, placed inside a vertical scrollable window 
        and add them to the Carousel widget. 
        """
        for p in HQ_pics:
            pic_bytes = self.donv_file.read(p)
            texture = Gdk.Texture.new_from_bytes(GLib.Bytes.new(pic_bytes))
            picture = Gtk.Picture.new_for_paintable(texture)
            picture.set_can_shrink(True)
            picture.set_hexpand(True)
            picture.set_content_fit(Gtk.ContentFit.CONTAIN)

            viewport = Gtk.Viewport()
            viewport.set_child(picture)
            viewport.set_vscroll_policy(Gtk.ScrollablePolicy.NATURAL)

            scroller = Gtk.ScrolledWindow()
            scroller.set_policy(
                Gtk.PolicyType.NEVER,
                Gtk.PolicyType.AUTOMATIC
            )
            scroller.set_child(viewport)
            scroller.set_hexpand(True)
            scroller.set_vexpand(True)

            self.pic_carousel.append(scroller)


def main(version):
    app = DonViewerApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main(None))

