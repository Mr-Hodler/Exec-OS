# Native applications: rules of practice

**Read this before** composing a native screen, carrying a design from one platform to the other, or judging a native application as fast. **These are rules of practice, taken from public interface skills and not read at an official page.** Each is a default: before one is the reason for a change, the platform's official page is read at run time (`native-apps.md` §1).

## 1. Two platforms, one product

| Rule of practice | Check |
|---|---|
| **Translate the idiom, never port it.** A screen made for one platform is redesigned in the other's navigation, back, controls and sheets | the two screens side by side: the same functions, counted; different components |
| **The same names, states and confirmations on both** (`interface-copy.md` §2, `dangerous-actions.md` §1) | the glossary and the ladder compared across the two |
| **The project file names the platforms**, the oldest system version of each, and the slowest supported device | read there, or asked once |

## 2. Navigation and the edges of the screen

| Rule of practice | Check |
|---|---|
| **Predictive back on Android.** The system's back gesture shows where it leads before it completes; no screen breaks it with a back of its own | each screen: the back gesture drawn slowly |
| **A navigation bar of three to five destinations; on wider windows, a rail** | the destinations counted; the window widened |
| **Edge to edge, with insets.** The ground runs under the system bars; text and controls stay inside the insets | each screen at the top and bottom edges, keyboard open and closed |
| **Tabs never slide.** Changing tab changes the content in place | each tab pressed |

## 3. Type and colour

| Rule of practice | Check |
|---|---|
| **Text in scalable units**, never a fixed one, so the person's text size is followed | the system text size at its largest: rows grow, nothing is cut |
| **Dynamic colour with a fallback.** Where the application takes the system's colours, a fixed scheme exists for the devices that give none; contrast is checked in both | both schemes looked at, with the states |

## 4. Motion, touch and speed

| Rule of practice | Check |
|---|---|
| **Native transitions are never rebuilt by hand.** The platform's own move between screens is used | a screen pushed and popped, beside a system application |
| **One haptic per event**, with the meaning the platform gives it | the events that vibrate, listed |
| **Judged on a release build, on the slowest supported device.** A debug build on a fast phone proves nothing | the build and the device named in the reply, or speed listed as not judged |

Gestures and interrupted motion: `gestures.md`.

## 5. Web pages inside the application

A page of the product shown in a web view follows the rules for the web (`page-and-settings.md` §3), keeps the safe areas, and gives the application's own way back.

## Checks for this file

- [ ] Each rule used was checked against the platform's page at run time, or said to be a rule of practice.
- [ ] The two platforms compared: same functions, names and states; idioms translated.
- [ ] Back, bars, insets and tabs tried by hand on each screen.
- [ ] Text at the largest system size; both colour schemes looked at.
- [ ] Speed judged on a release build on the slowest supported device, or not judged.
- [ ] A default of this file applied only where the project has no token or decision.
