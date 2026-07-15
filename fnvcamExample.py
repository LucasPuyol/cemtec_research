#!/usr/bin/python3
# EAR Controlled (EAR99)
# WARNING: This document contains technology subject to the Export Administration Regulations (EAR)
# (15 C.F.R. Sections 730-774).  Export or diversion contrary to law is prohibited.

import fnv
import fnv.reduce
import fnv.cam
import fnv.file
import sys
import os
import shlex
import threading

args = sys.argv[1:]
lower_args = list(map(lambda s: s.lower(), args))

print("Searching for cameras...")

def get_arg_value(name, default=None):
	global args, lower_args

	ret = default
	if name.lower() in lower_args:
		pos = lower_args.index(name.lower())
		ret = args[pos + 1]
		del lower_args[pos:pos+2]
		del args[pos:pos+2]

	return ret

def get_arg_opt(name):
	global args, lower_args

	ret = False
	if name.lower() in lower_args:
		pos = lower_args.index(name.lower())
		ret = True
		del lower_args[pos:pos+1]
		del args[pos:pos+1]

	return ret

camFile = get_arg_value("-CamFile")
selectIdentity = get_arg_value("-SelectIdentity")
selectOnly = get_arg_opt("-SelectOnly")
enableEmulators = get_arg_opt("-Emu")

if (camFile is not None and (selectOnly or selectIdentity is not None)) or \
	(selectOnly and (camFile is not None or selectIdentity is not None)) or \
	(selectIdentity is not None and (camFile is not None or selectOnly)):
	print("Error: You can only specify one of the CamFile, SelectOnly, and SelectIdentity options.")
	exit(1)

if camFile is not None:
	camInfo = fnv.cam.CameraInfo()
	camInfo.load(camFile)
elif selectOnly:
	finder = fnv.cam.CameraFinder()
	finder.enable_emulators = enableEmulators
	cameras = finder.find()

	if not cameras:
		print("No cameras found.")
		exit(1)

	if len(cameras) > 1:
		print("Multiple cameras found:")
		for cam in cameras:
			print(cam.identity)
		exit(1)

	camInfo = cameras[0]
elif selectIdentity is not None:
	finder = fnv.cam.CameraFinder()
	finder.enable_emulators = enableEmulators
	cameras = finder.find()

	if not cameras:
		print("No cameras found.")
		exit(1)

	camInfo = None
	for cam in cameras:
		if cam.identity == selectIdentity:
			camInfo = cam

	if camInfo is None:
		print("Camera with identity " + selectIdentity + " not found.")
		exit(1)
else:
	finder = fnv.cam.CameraFinder()
	finder.enable_emulators = enableEmulators
	cameras = finder.find()

	if not cameras:
		print("No cameras found.")
		exit(1)

	print("Select a camera:")
	for i in range(len(cameras)):
		print(str(i) + ") " + cameras[i].identity)
	print(str(len(cameras)) + ") Cancel")

	i = int(input("> "))

	if i == len(cameras):
		print("Select canceled.")
		exit(1)

	camInfo = cameras[i]

camera = fnv.cam.Camera()

camera.camera_info = camInfo

if not camera.connect():
	print("Failed to connect.")
	exit(1)

while True:
	args = shlex.split(input("> "))

	if len(args) == 0:
		continue

	if args[0].lower() == "quit" or args[0].lower() == "exit":
		break
	elif args[0].lower() == "help":
		print("quit/exit: exit the application.")
		print("record <num frames> <out filename>: record to memory and then write to a file.")
		print("recordstart <out filename>: record to directly to a file.")
		print("recordstop: stop recording.")
		print("grab: grab a frame.")
		print("grabsuperframe: grab a superframe.")
		print("savecsv <out filename>: write currently grabbed frame to a csv file.")
		print("unit: set the desired output units.")
		print("temptype: set the desired output temperature unit.")
		print("objpar: print the current object parameters.")
		print("emissivity: set the emissivity object parameter.")
		print("distance: set the distance object parameter.")
		print("resetobjpar: reset the object parameters to the values from the camera.")
		print("update: update the frame with any unit/object parameter changes.")
		print("window: change the window size.")
		# importante
		print("cal: set the active factory calibration.")
		print("inttime: set the integration time.")
		print("framerate: set the frame rate.")
		print("seqmode: set sequencing mode.")
		#############
		print("activepreset: set active preset.")
		print("info: display window size, integration time, frame rate info.")
	elif args[0].lower() == "grab":
		camera.flush()
		camera.start_acquire()
		if camera.grab_frame():
			
			frameInfo = camera.frame_info
			imageRoi = camera.rois[0]
			print("Image min:", imageRoi.min_value)
			print("Image max:", imageRoi.max_value)
			print("Image mean:", imageRoi.mean)
			print("Preset:", frameInfo.preset)
			print("Frame Number:", frameInfo.frame)
			print("Time:", frameInfo.time)
			camera.end_acquire()
		else:
			print("Grab failed.")
	elif args[0].lower() == "grabsuperframe":
		camera.flush()
		if camera.grab_frame(fnv.Preset.SUPERFRAME):
			frameInfo = camera.frame_info
			imageRoi = camera.rois[0]
			print("Image min:", imageRoi.min_value)
			print("Image max:", imageRoi.max_value)
			print("Image mean:", imageRoi.mean)
			print("Preset:", frameInfo.preset)
			print("Frame Number:", frameInfo.frame)
			print("Time:", frameInfo.time)
		else:
			print("Grab failed.")
	elif args[0].lower() == "savecsv":
		if len(args) == 2:
			if camera.has_grabbed_frame:
				width = camera.width
				height = camera.height
				final = camera.final
				with open(args[1], 'w') as f:
					for y in range(height):
						for x in range(width):
							if x != 0:
								f.write(",")
							f.write(str(final[y * width + x]))
						f.write("\n")
		else:
			print("Usage is:")
			print("savecsv <filename>")
	elif args[0].lower() == "record":
		if len(args) == 3:
			numFrames = int(args[1])
			outFile = args[2]

			(frame_width, frame_height, pixel_type, tap_geometry) = camera.frame_size

			frameSize = frame_width * frame_height
			frames = fnv.array(camera.data_type, numFrames * frameSize)

			camera.flush()
			camera.start_acquire()
			for i in range(numFrames):
				camera.grab_frame_raw(frames, i * frameSize, frameSize)
			camera.end_acquire()




			file = fnv.file.ImagerFileWriter(outFile, camera.reduce_objects)
			for i in range(numFrames):
				file.put_frame(frames, i * frameSize, frameSize)
			file.close()




			
		else:
			print("Usage is:")
			print("record <num frames> <filename>")
	elif args[0].lower() == "recordstart":
		if len(args) == 2:
			outFile = args[1]

			(frame_width, frame_height, pixel_type, tap_geometry) = camera.frame_size

			frameSize = frame_width * frame_height
			frame = fnv.array(camera.data_type, frameSize)

			file = fnv.file.ImagerFileWriter(outFile, camera.reduce_objects)

			camera.flush()
			camera.start_acquire()

			recording = True
			def grab_proc(camera, frame, file):
				global recording

				while recording:
					camera.grab_frame_raw(frame)
					file.put_frame(frame)

			recordThread = threading.Thread(target=grab_proc, args=(camera, frame, file))
			recordThread.start()

			while True:
				args = shlex.split(input("> "))

				if len(args) == 0:
					continue

				if args[0].lower() == "stop" or args[0].lower() == "recordstop":
					break

			recording = False
			recordThread.join()
			camera.end_acquire()
			file.close()
		else:
			print("Usage is:")
			print("recordstart <filename>")
	elif args[0].lower() == "unit":
		units = camera.supported_units
		unit = camera.unit
		print("Select a unit:")
		for i in range(len(units)):
			print(str(i) + ")", units[i], "(active)" if unit == units[i] else "")
		print(str(len(units)) + ") Cancel")
		sel = int(input("> "))
		if sel != len(units):
			camera.unit = units[sel]
	elif args[0].lower() == "temptype":
		tempTypes = [fnv.TempType.CELSIUS, fnv.TempType.KELVIN, fnv.TempType.FAHRENHEIT, fnv.TempType.RANKINE]
		tempType = camera.temp_type
		print("Select a temperature type:")
		for i in range(len(tempTypes)):
			print(str(i) + ")", tempTypes[i], "(active)" if tempType == tempTypes[i] else "")
		print(str(len(tempTypes)) + ") Cancel")
		sel = int(input("> "))
		if sel != len(tempTypes):
			camera.temp_type = tempTypes[sel]
	elif args[0].lower() == "objpar":
		objPar = camera.object_parameters

		print("emissivity: {0:0.3f}".format(objPar.emissivity))
		print("reflected temp: {0:0.2f}".format(objPar.reflected_temp))
		print("distance: {0:0.2f}".format(objPar.distance))
		print("atmosphere temp: {0:0.2f}".format(objPar.atmosphere_temp))
		print("relative humidity: {0:0.2f}".format(objPar.relative_humidity * 100))
		print("transmission: {0:0.3f}".format(objPar.atmospheric_transmission))
	elif args[0].lower() == "emissivity":
		if len(args) == 2:
			objPar = camera.object_parameters
			objPar.emissivity = float(args[1])
			camera.object_parameters = objPar
		else:
			print("Usage is:")
			print("emissivity <value 0 to 1>")
	elif args[0].lower() == "distance":
		if len(args) == 2:
			objPar = camera.object_parameters
			objPar.distance = float(args[1])
			camera.object_parameters = objPar
		else:
			print("Usage is:")
			print("emissivity <value in meters>")
	elif args[0].lower() == "resetobjpar":
		camera.reset_object_parameters()
	elif args[0].lower() == "update":
		if camera.update_frame():
			imageRoi = camera.rois[0]
			print("Image min:", imageRoi.min_value)
			print("Image max:", imageRoi.max_value)
			print("Image mean:", imageRoi.mean)
	elif args[0].lower() == "window":
		sizes = camera.controller.window_sizes
		window = camera.controller.get_window()
		windowIndex = camera.controller.get_window_size_index()
		print("Current window: " + str(window['width']) + "x" + str(window['height']) + " (" + str(window['x']) + "," + str(window['y']) + ")")
		print("Select a window size:")
		for i in range(len(sizes)):
			print(str(i) + ")", str(sizes[i][0]) + "x" + str(sizes[i][1]), "(active)" if windowIndex == i else "")
		print(str(len(sizes)) + ") Cancel")
		sel = int(input("> "))
		if sel != len(sizes):
			camera.controller.set_window_size_index(sel)
	elif args[0].lower() == "cal":
		if not camera.controller.is_factory_calibrated:
			print("Camera is not factory calibrated.")
			continue
		cals = camera.controller.factory_calibrations
		numPresets = camera.controller.number_of_presets
		preset = 0
		if numPresets > 1:
			print("Select a preset:")
			for i in range(numPresets):
				print(str(i) + ") Preset", i)
			print(str(numPresets) + ") Cancel")
			sel = int(input("> "))
			if sel == numPresets:
				continue
			preset = sel
		active = camera.controller.get_active_factory_calibration(preset)
		print("Select a calibration:")
		print("-1) Unload")
		for i in range(len(cals)):
			print(str(i) + ")", cals[i]['name'], "(active)" if active == i else "")
		print(str(len(cals)) + ") Cancel")
		sel = int(input("> "))
		if sel != len(cals):
			camera.controller.set_active_factory_calibration(preset, sel)
	elif args[0].lower() == "inttime":
		numPresets = camera.controller.number_of_presets
		preset = 0
		if numPresets > 1:
			print("Select a preset:")
			for i in range(numPresets):
				print(str(i) + ") Preset", i)
			print(str(numPresets) + ") Cancel")
			sel = int(input("> "))
			if sel == numPresets:
				continue
			preset = sel
		camera.controller.set_integration_time(preset, float(input("Enter integration time in milliseconds: ")))
	elif args[0].lower() == "framerate":
		numPresets = camera.controller.number_of_presets
		preset = 0
		if numPresets > 1:
			print("Select a preset:")
			for i in range(numPresets):
				print(str(i) + ") Preset", i)
			print(str(numPresets) + ") Superframe")
			print(str(numPresets + 1) + ") Cancel")
			sel = int(input("> "))
			if sel == numPresets + 1:
				continue
			preset = sel
		rate = float(input("Enter frame rate in hertz: "))
		if preset == numPresets:
			camera.controller.set_superframe_rate(rate)
		else:
			camera.controller.set_frame_rate(preset, rate)
	elif args[0].lower() == "seqmode":
		modes = camera.controller.sequencing_modes
		mode = camera.controller.get_sequencing_mode()
		for i in range(len(modes)):
			print(str(i) + ") Preset", modes[i], "(active)" if mode == modes[i] else "")
		print(str(len(modes)) + ") Cancel")
		sel = int(input("> "))
		if sel != len(modes):
			camera.controller.set_sequencing_mode(modes[sel])
	elif args[0].lower() == "activepreset":
		numPresets = camera.controller.number_of_presets
		active = camera.controller.get_active_preset()
		print("Select a preset:")
		for i in range(numPresets):
			print(str(i) + ") Preset", i, "(active)" if active == i else "")
		print(str(numPresets) + ") Cancel")
		sel = int(input("> "))
		if sel != numPresets:
			camera.controller.set_active_preset(sel)
	elif args[0].lower() == "info":
		seq = camera.controller.get_sequencing_mode()
		window = camera.controller.get_window()
		numPresets = camera.controller.number_of_presets
		intTimes = []
		frameRates = []
		for ps in range(numPresets):
			intTimes.append(camera.controller.get_integration_time(ps))
			frameRates.append(camera.controller.get_frame_rate(ps))
		print("Window: " + str(window['width']) + "x" + str(window['height']) + " (" + str(window['x']) + "," + str(window['y']) + ")")
		print("Sequencing Mode:", seq)
		if seq == fnv.cam.SequencingMode.SINGLE_PRESET:
			activePreset = camera.controller.get_active_preset()
			print("a intTime frameRate")
			for ps in range(numPresets):
				print("{0} {1:7.4f} {2:6.1f}".format("*" if activePreset == ps else " ", intTimes[ps], frameRates[ps]))
		elif seq == fnv.cam.SequencingMode.PRESET_SEQUENCING:
			print("dwel intTime frameRate")
			for ps in range(numPresets):
				dwell = camera.controller.get_dwell_count(ps)
				print("{0:4d} {1:7.4f} {2:6.1f}".format(dwell, intTimes[ps], frameRates[ps]))
		elif seq == fnv.cam.SequencingMode.SUPERFRAMING:
			print("e intTime")
			for ps in range(numPresets):
				en = camera.controller.get_subframe_enabled(ps)
				print("{0} {1:7.4f}".format("*" if en else " ", intTimes[ps]))
			sfRate = camera.controller.get_superframe_rate()
			print("rate: {0:4.1f}".format(sfRate))
	else:
		print("Unknown command, try help.")
