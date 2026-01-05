# Homelab Project

## Overview

I'm starting a brand new project to track the devices in my home lab. It will be a web app that I can login and list the various devices they perform.

## Requirements

The following are the requirements for this homelab tracking application:

- Track the following information per device
  - Hostname
  - Short Name
  - IP Address
  - Role/Category of Device
    - Color coded category
    - Default categories
    - Ability to change/add categories
  - Network Name
  - Hypervisor (if applicable)
- Ability to export and import device lists in CSV format
- Authenticate to the application and only view only the lab devices that user created

This application should be able to run in a docker container and should work on both x64 machines and also on Raspberry PI devices. I will leverage a gitlab setup to track things so will need the proper .gitignore setup as well.

We will document things in the following ways

- Advancements.md
  - This will track what we do each coding session and will need to be updated as we go along
- Setup.md which will cover any setup instructions
- Readme.md
  - Cover any typical readme information
- TODO.md
  - THis will be where we track all the todo items in the project

This should provide a really good start to this project, we are starting with an empty folder so go ahead and build the project.
