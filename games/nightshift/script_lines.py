"""Every spoken or subtitled line, and every readable note (agent G writes,
agent C voices the LINES with macOS TTS).

LINES = [(id, speaker, text), ...]
  speakers: "sam" (inner voice / narration), "marla" (on the phone), "ray",
            "customer", "gil", "cop", "radio"
NOTES = [(id, title, body), ...]   body uses "\n" between paragraphs.

Ids are stable: other modules reference them. Numbered families
(cust_greet_1..N etc.) can be picked at random with the *_COUNT constants.

Tone: grounded, sad, unsettling. Ray is a grieving, ill man, not a monster.
"""

LINES = [
    # ---------------------------------------------------------------- Sam: intro
    ("sam_intro_1", "sam", "Nine o'clock. Third night on the job."),
    ("sam_intro_2", "sam", "Rain hasn't stopped since noon."),
    ("sam_intro_3", "sam", "Clock in. Don't screw this up."),

    # ---------------------------------------------------------------- tutorial nudges
    ("tut_clock_in", "sam", "Clock in first. The punch clock's in the office."),
    ("tut_clock_in_2", "sam", "Office is through the back. Clock in."),
    ("tut_phone", "sam", "That's the store phone. Better get it."),
    ("tut_coffee", "sam", "I can barely keep my eyes open. Coffee."),
    ("tut_coffee_2", "sam", "Coffee machine's by the front window."),
    ("tut_register", "sam", "Somebody's waiting at the register."),
    ("tut_register_2", "sam", "Don't keep them waiting. Get behind the counter."),
    ("tut_restock", "sam", "Aisle two is empty. Boxes are in the back room."),
    ("tut_restock_2", "sam", "Grab a box off the pallet. Fill the shelf."),
    ("tut_mop", "sam", "That's going to get tracked everywhere. Mop's in the back."),
    ("tut_mop_2", "sam", "Fill the bucket at the sink first."),
    ("tut_lock", "sam", "One o'clock. Lock the front door. Flip the sign."),
    ("tut_trash", "sam", "Last thing. Trash goes out to the dumpster."),
    ("tut_trash_2", "sam", "Back exit's past the stock shelves."),
    ("tut_breaker", "sam", "The breaker panel. It's in the office."),
    ("tut_flashlight", "sam", "There's a flashlight under the counter."),
    ("tut_cctv", "sam", "The cameras. I can watch from the office."),

    # ---------------------------------------------------------------- task reactions
    ("sam_clocked_in", "sam", "Okay. On the clock."),
    ("sam_coffee_1", "sam", "God, that's bad coffee. Perfect."),
    ("sam_coffee_2", "sam", "Burnt. Still better than nothing."),
    ("sam_coffee_3", "sam", "Okay. Okay. I'm awake."),
    ("sam_checkout_1", "sam", "Have a good night."),
    ("sam_checkout_2", "sam", "Drive safe out there."),
    ("sam_checkout_done", "sam", "Rush is over. If you can call it a rush."),
    ("sam_restock_done", "sam", "Shelf's full. Marla will be thrilled."),
    ("sam_spill", "sam", "Great. Soda all over aisle one."),
    ("sam_mop_done", "sam", "Good as new. Mostly."),
    ("sam_locked", "sam", "Locked. Sign's flipped. We're closed."),
    ("sam_drawer", "sam", "Drawer's short again. Whatever."),
    ("sam_trash_out", "sam", "It's so dark back here."),
    ("sam_dumpster_1", "sam", "The lid's open. Bags are torn up."),
    ("sam_dumpster_2", "sam", "Someone's been eating out of here."),
    ("sam_dumpster_3", "sam", "There's a pill bottle. Somebody's name on it."),
    ("sam_trash_done", "sam", "Done. Inside. Now."),
    ("sam_act2_end", "sam", "Five hours till Dale opens. Just sit tight."),

    # ---------------------------------------------------------------- tired
    ("sam_tired_1", "sam", "My eyes keep closing."),
    ("sam_tired_2", "sam", "I need more coffee."),
    ("sam_tired_3", "sam", "Stay awake. Stay awake."),

    # ---------------------------------------------------------------- leaving early
    ("shift_not_over", "sam", "My shift isn't over yet."),
    ("shift_not_over_2", "sam", "My shift isn't over yet. Damn it."),
    ("shift_not_over_3", "sam", "Can't just walk out. I need this job."),
    ("shift_not_over_4", "sam", "Marla would kill me. Back to work."),
    ("shift_not_over_5", "sam", "Hours to go. Get back inside."),
    ("sam_not_alley", "sam", "Nothing out back for me yet."),
    ("sam_door_locked_1", "sam", "The keys. They're gone from the hook."),
    ("sam_door_locked_2", "sam", "It's locked. I can't get out."),
    ("sam_door_locked_3", "sam", "He has the keys. He locked me in."),

    # ---------------------------------------------------------------- hints & glimpses
    ("sam_glimpse_pump", "sam", "Was someone standing at pump four?"),
    ("sam_glimpse_pump_2", "sam", "Nobody. Just the rain."),
    ("sam_glimpse_window", "sam", "Someone was at the window."),
    ("sam_glimpse_cctv", "sam", "There's somebody behind the building."),
    ("sam_restroom_1", "sam", "Restroom's locked. From the inside."),
    ("sam_restroom_2", "sam", "Hello? Anyone in there?"),
    ("sam_restroom_3", "sam", "Now it's open. Nobody inside."),
    ("sam_knock", "sam", "Was that the back door?"),
    ("sam_flicker", "sam", "Come on, lights. Not tonight."),
    ("sam_after_ray", "sam", "Okay. That was something."),
    ("sam_after_ray_2", "sam", "Danny. Who's Danny?"),
    ("sam_note_read", "sam", "That's the same name."),

    ("sam_after_gil", "sam", "Poor guy. I hope he gets home okay."),
    ("sam_after_gil_bad", "sam", "He was just scared. I shouldn't have done that."),

    # ---------------------------------------------------------------- quiet moments (act 1)
    ("sam_idle_1", "sam", "Nothing out there but trees and rain."),
    ("sam_idle_2", "sam", "Who buys gas at this hour?"),
    ("sam_idle_3", "sam", "Marla said nights were quiet. She wasn't lying."),
    ("sam_idle_4", "sam", "That fridge hum is getting into my head."),
    ("sam_idle_5", "sam", "Rent's due Friday. Keep going."),
    ("sam_idle_6", "sam", "Feels like someone's watching the windows."),

    # ---------------------------------------------------------------- act 3
    ("sam_power_out", "sam", "No, no, no. The power's out."),
    ("sam_power_out_2", "sam", "Breaker's in the office. Go."),
    ("sam_power_back", "sam", "Lights. Thank God."),
    ("sam_power_again", "sam", "Again? That's not the storm."),
    ("sam_someone_inside", "sam", "Someone's in here with me."),
    ("sam_hide", "sam", "Stay quiet. Stay out of sight."),
    ("sam_hide_2", "sam", "Don't run. He'll hear me."),
    ("sam_photo_find", "sam", "A photo. Wedged behind the shelf."),
    ("sam_photo_name", "sam", "Danny. That's Danny."),
    ("sam_photo_think", "sam", "He doesn't want to hurt me. He wants his son."),
    ("sam_three", "sam", "Three o'clock. Three more hours."),
    ("sam_four", "sam", "Four. Keep breathing."),
    ("sam_five", "sam", "Five. Almost there."),
    ("sam_dawn", "sam", "Is that the sun?"),
    ("sam_night_1", "sam", "Every sound is louder in the dark."),
    ("sam_night_2", "sam", "Is that the rain, or footsteps?"),
    ("sam_night_3", "sam", "Don't think about the alley."),
    ("sam_night_4", "sam", "He's not a monster. He's just lost."),

    # ---------------------------------------------------------------- Marla: intro call
    ("marla_intro_1", "marla", "Hey, Sam, it's Marla. You get in okay?"),
    ("marla_intro_2", "marla", "Good. Punch in, put on a fresh pot."),
    ("marla_intro_3", "marla", "Aisle two's been empty since Tuesday. Stock's in the back."),
    ("marla_intro_4", "marla", "Close up at one. Lock up, trash out back."),
    ("marla_intro_5", "marla", "Then sit tight till Dale opens at six."),
    ("marla_intro_6", "marla", "Storm's supposed to get bad. Stay inside."),
    ("marla_intro_7", "marla", "Call me if anything's weird. Anything."),

    # ---------------------------------------------------------------- Marla: mid-shift check-in
    ("marla_mid_1", "marla", "Sam, it's me. Everything quiet?"),
    ("marla_mid_2", "sam", "An old man came in. Paid in coins."),
    ("marla_mid_3", "marla", "Gray coat? Talks about Danny?"),
    ("marla_mid_4", "marla", "That's Ray. He worked here twenty years."),
    ("marla_mid_5", "marla", "If Ray comes around, don't give him anything."),
    ("marla_mid_6", "marla", "Just call me. Okay?"),
    ("marla_mid_7", "marla", "He's not a bad man. He's just sick."),
    ("marla_mid_8", "marla", "And this week is hard for him."),

    # ---------------------------------------------------------------- Marla: the late call
    ("marla_late_1", "marla", "Sam. It's me."),
    ("marla_late_2", "marla", "Sorry. I had a couple glasses of wine."),
    ("marla_late_3", "marla", "It's ten years tonight. I forgot. How did I forget?"),
    ("marla_late_4", "marla", "Danny closed on a night like this. Raining."),
    ("marla_late_5", "marla", "They never found who did it."),
    ("marla_late_6", "marla", "Ray stopped taking his medicine in the spring."),
    ("marla_late_7", "marla", "Sam, don't go out back alone. Okay?"),
    ("marla_late_8", "marla", "Never mind me. Lock up at one. Goodnight."),

    # ---------------------------------------------------------------- Marla: voicemail (act 3)
    ("marla_vm_1", "marla", "Sam, pick up. Please pick up."),
    ("marla_vm_2", "marla", "Ray's not in the shed. His things are gone."),
    ("marla_vm_3", "marla", "I called the police. The creek's over the road."),
    ("marla_vm_4", "marla", "They can't get through till it drops."),
    ("marla_vm_5", "marla", "Lock yourself in the office. Don't let him in."),
    ("marla_vm_6", "marla", "He thinks you're the one who hurt Danny."),
    ("marla_vm_7", "marla", "I'm so sorry, Sam. I should have told you."),

    # ---------------------------------------------------------------- Ray: act 1
    ("ray_coins", "ray", "Just the coffee. I got coins."),
    ("ray_counting", "ray", "Eighty five. Ninety. Hold on."),
    ("ray_not_danny", "ray", "You're not Danny."),
    ("ray_act1_2", "ray", "He works nights. Same as you."),
    ("ray_act1_3", "ray", "Lock the back door, son. Lock it."),
    ("ray_glimpse_1", "ray", "Danny?"),

    # ---------------------------------------------------------------- Ray: act 3 (stalking, confused)
    ("ray_stalk_1", "ray", "Danny? You on tonight?"),
    ("ray_stalk_2", "ray", "Who's in there? This is my store."),
    ("ray_stalk_3", "ray", "I brought you coffee, son. It's getting cold."),
    ("ray_stalk_4", "ray", "I know you're in here. I hear the floor."),
    ("ray_stalk_5", "ray", "Twenty years I opened this place."),
    ("ray_stalk_6", "ray", "The radio said rain. It always says rain."),

    # ---------------------------------------------------------------- Ray: act 3 (hunting, the delusion)
    ("ray_hunt_1", "ray", "I saw you. Behind the counter. Like him."),
    ("ray_hunt_2", "ray", "You came back. They always come back."),
    ("ray_hunt_3", "ray", "Ten years. Ten years I waited for you."),
    ("ray_hunt_4", "ray", "Where is he? What did you do with him?"),
    ("ray_hunt_5", "ray", "You wore a hood. I remember. I remember."),
    ("ray_hunt_6", "ray", "Don't run. Danny didn't get to run."),
    ("ray_search_1", "ray", "Where'd you go?"),
    ("ray_search_2", "ray", "I can wait. I'm good at waiting."),
    ("ray_search_3", "ray", "I'm not gonna hurt you. Come out."),
    ("ray_search_4", "ray", "My head. Stop. Stop it."),
    ("ray_door", "ray", "Open the door. Open it."),
    ("ray_breaker", "ray", "Lights off. Then he can't see me."),

    # ---------------------------------------------------------------- Ray: the photo
    ("ray_photo_1", "ray", "Where did you get that?"),
    ("ray_photo_2", "ray", "That's his first night. I took that."),
    ("ray_photo_3", "ray", "He wanted to fix cars. Did you know that?"),
    ("ray_photo_4", "ray", "You're not him. You're just a kid."),
    ("ray_photo_5", "ray", "Oh God. What am I doing?"),
    ("ray_photo_6", "ray", "I'm so tired, son. I'm so tired."),
    ("ray_photo_7", "ray", "Here. The keys. I'm sorry."),

    # ---------------------------------------------------------------- Ray: caught
    ("ray_caught_1", "ray", "Got you. Got you."),
    ("ray_caught_2", "ray", "Why did you do it? Why?"),

    # ---------------------------------------------------------------- customers (random barks)
    ("cust_greet_1", "customer", "Hey."),
    ("cust_greet_2", "customer", "Evening. Just this, thanks."),
    ("cust_greet_3", "customer", "Twenty on pump two, too."),
    ("cust_greet_4", "customer", "Nasty out there, huh?"),
    ("cust_greet_5", "customer", "You guys sell umbrellas?"),
    ("cust_greet_6", "customer", "How's it going?"),
    ("cust_wait_1", "customer", "Hello? Anybody working?"),
    ("cust_wait_2", "customer", "I'm kind of in a hurry here."),
    ("cust_wait_3", "customer", "Seriously? Come on."),
    ("cust_wait_4", "customer", "I'll just leave the money, then."),
    ("cust_wait_5", "customer", "Is there someone in the back?"),
    ("cust_wait_6", "customer", "Excuse me?"),
    ("cust_bye_1", "customer", "Thanks. Night."),
    ("cust_bye_2", "customer", "Stay dry."),
    ("cust_bye_3", "customer", "Have a good one."),
    ("cust_bye_4", "customer", "Thanks, man."),
    ("cust_scared_1", "customer", "Whoa, whoa! What are you doing?"),
    ("cust_scared_2", "customer", "Get away from me!"),
    ("cust_scared_3", "customer", "What's wrong with you?"),
    ("cust_scared_4", "customer", "I'm calling the cops!"),
    ("cust_scared_5", "customer", "There's somebody standing out by the pumps."),
    ("cust_hit_1", "customer", "Ow! Hey!"),
    ("cust_hit_2", "customer", "Are you insane?"),
    ("cust_hit_3", "customer", "Stop! Please!"),
    ("cust_hit_4", "customer", "Help! Somebody help!"),
    ("cust_hit_5", "customer", "Okay, okay, I'm going!"),
    ("cust_spill", "customer", "Oh, shoot. Sorry about the mess."),
    ("cust_creek", "customer", "Miller Creek's almost over the road."),
    ("cust_old_man", "customer", "Some old guy's just standing out there in the rain."),
    ("cust_restroom", "customer", "Your restroom's locked, by the way."),

    # ---------------------------------------------------------------- Gil (panic episode)
    ("gil_order", "gil", "Just a coffee. Black. Please."),
    ("gil_panic_1", "gil", "I can't. I can't breathe."),
    ("gil_panic_2", "gil", "Something's wrong. My heart. My heart."),
    ("gil_panic_3", "gil", "Don't. Don't come close. Please."),
    ("gil_panic_4", "gil", "The lights are too loud."),
    ("gil_panic_5", "gil", "I think I'm dying. Am I dying?"),
    ("gil_panic_6", "gil", "I'm sorry. I'm sorry. I'm sorry."),
    ("gil_sam_calm_1", "sam", "Hey. You're okay. You're safe here."),
    ("gil_sam_calm_2", "sam", "Breathe with me. In. And out."),
    ("gil_sam_calm_3", "sam", "Take your time. Nobody's rushing you."),
    ("gil_calm_1", "gil", "Okay. Okay. In, and out."),
    ("gil_calm_2", "gil", "It's passing. It passes."),
    ("gil_calm_3", "gil", "I'm Gil. Sorry. It happens sometimes."),
    ("gil_calm_4", "gil", "Thank you. Really. Most people just stare."),
    ("gil_thanks", "gil", "You're a good kid. Be careful tonight."),
    ("gil_sam_out", "sam", "You need to leave. Now."),
    ("gil_out_1", "gil", "Okay. I'm going. I'm going."),
    ("gil_out_2", "gil", "I didn't do anything. I'm sorry."),
    ("gil_hit", "gil", "Please! I'm sick, I'm just sick!"),

    # ---------------------------------------------------------------- cop (trooper in act 1, endings)
    ("cop_coffee_1", "cop", "Evening. Large coffee, if it's fresh."),
    ("cop_coffee_2", "cop", "Route nine might close. Creek's rising."),
    ("cop_coffee_3", "cop", "You see anybody hanging around, call it in."),
    ("cop_dawn_1", "cop", "You the clerk? You alright?"),
    ("cop_dawn_2", "cop", "We found him in the shed out back. Asleep."),
    ("cop_arrest_1", "cop", "Hands where I can see them."),
    ("cop_arrest_2", "cop", "We got three calls about this place tonight."),

    # ---------------------------------------------------------------- radio
    ("radio_weather_1", "radio", "Flash flood warning for Pine County until six AM."),
    ("radio_weather_2", "radio", "Route nine near Miller Creek may become impassable."),
    ("radio_weather_3", "radio", "Stay off the roads if you can. It's a wet one, folks."),
    ("radio_song_1", "radio", "Here's an old one, for everyone working late tonight."),
    ("radio_song_2", "radio", "Something slow for a rainy night."),
    ("radio_news_1", "radio", "Ten years ago tonight, a clerk was killed on Route nine."),
    ("radio_news_2", "radio", "The case remains unsolved. Anyone with information is asked to call."),
    ("radio_late_1", "radio", "It's two AM. If you're still up, we're still here."),
    ("radio_late_2", "radio", "Power outages reported across the county."),
    ("radio_static", "radio", "Static. Then nothing."),

    # ---------------------------------------------------------------- endings (narration)
    ("end_dawn_1", "sam", "At six, the rain stopped."),
    ("end_dawn_2", "sam", "They found Ray asleep in the shed, holding an empty cup."),
    ("end_dawn_3", "sam", "I never went back. I think about him every night."),
    ("end_danny_1", "sam", "He put the keys on the counter and sat down on the floor."),
    ("end_danny_2", "sam", "We waited for morning together. He told me about Danny."),
    ("end_danny_3", "sam", "He's getting help now. He sends Marla a card every spring."),
    ("end_caught_1", "sam", "He didn't see me. He saw the man who took his son."),
    ("end_arrest_1", "sam", "The sirens came at dawn. They weren't for Ray."),
    ("end_arrest_2", "sam", "Ray watched from the trees as they took me away."),
]

NOTES = [
    ("note_marla", "STICKY NOTE (register)",
     "SAM -\n"
     "CLOSING @ 1:00\n"
     "1. Lock front door + flip sign\n"
     "2. Count drawer (it's always short, don't panic)\n"
     "3. Trash to the dumpster out back\n"
     "4. Keys stay on the hook in the office!\n"
     "Dale opens at 6. Coffee is free for you, not for everyone.\n"
     "- M"),
    ("note_schedule", "OLD SCHEDULE (yellowed)",
     "LAST STOP - NIGHT SCHEDULE - OCTOBER\n"
     "MON  R. - OPEN    D. - CLOSE\n"
     "TUE  R. - OPEN    D. - CLOSE\n"
     "WED  R. - OPEN    D. - CLOSE\n"
     "THU  R. - OPEN    D. - CLOSE\n"
     "FRI  R. - OPEN    D. - CLOSE\n"
     "Someone has circled Friday in pen, over and over."),
    ("note_clipping", "NEWSPAPER CLIPPING",
     "PINE COUNTY RECORD\n"
     "CLERK, 19, KILLED IN ROUTE 9 ROBBERY\n"
     "Daniel 'Danny' Kessler was working the night shift at the Last Stop "
     "station when a man in a dark hooded jacket entered shortly before 1 a.m.\n"
     "The register was emptied. No arrests have been made.\n"
     "Kessler's father, Raymond, has worked at the station for ten years. "
     "'He was going to be a mechanic,' he said."),
    ("note_quit", "NOTE (taped inside the desk drawer)",
     "To whoever's next.\n"
     "I'm not coming back. Tell Marla sorry.\n"
     "There's an old man who stands at pump 4 when it rains. He knocked on the "
     "back door at 3 a.m. and asked if Danny was working.\n"
     "Marla says he's harmless. He probably is. He's just so sad it scared me.\n"
     "Don't take the trash out after dark.\n"
     "- Kev"),
    ("note_meds", "PHARMACY LABEL (torn, from the dumpster)",
     "COUNTY PHARMACY\n"
     "KESSLER, RAYMOND\n"
     "Take 1 tablet by mouth twice daily. Do not stop suddenly.\n"
     "Refills: 0\n"
     "Filled: March\n"
     "The bottle is empty. It has been rained on for months."),
    ("note_photo", "PHOTO (back)",
     "Faded ballpoint, careful handwriting:\n"
     "'Danny - first night on the register.\n"
     "So proud of you, kiddo. Lock the back.\n"
     "- Dad'"),
]

# ---------------------------------------------------------------- ending screens (ui_show_ending)
ENDINGS = [
    # (ending_id, title, body)
    (1, "DAWN",
     "At six the rain stopped and the sky went gray over the pines.\n"
     "The police found Ray asleep in the storm shed, holding an empty coffee cup.\n"
     "He was taken to County. Marla closed the station for a week.\n"
     "You never went back. Some nights you still check the locks twice."),
    (2, "DANNY",
     "Ray looked at the photo for a long time.\n"
     "Then he put the keys on the counter, sat down on the wet floor, and cried.\n"
     "You waited for morning together. He told you Danny wanted to fix cars.\n"
     "Ray is getting help now. Every spring, Marla gets a card."),
    (3, "CAUGHT",
     "He didn't see you.\n"
     "He saw the man who took his son, ten years ago, on a night just like this."),
    (4, "ARRESTED",
     "The sirens came at dawn. They weren't for Ray.\n"
     "Three people called the police about the clerk at Last Stop.\n"
     "From the trees behind the station, an old man watched them take you away."),
]

LINE_COUNT = len(LINES)
NOTE_COUNT = len(NOTES)
CUST_GREET_COUNT = 6
CUST_WAIT_COUNT = 6
CUST_BYE_COUNT = 4
CUST_SCARED_COUNT = 5
CUST_HIT_COUNT = 5
GIL_PANIC_COUNT = 6
GIL_CALM_COUNT = 4
RAY_STALK_COUNT = 6
RAY_HUNT_COUNT = 6
RAY_SEARCH_COUNT = 4
RAY_PHOTO_COUNT = 7
SHIFT_NOT_OVER_COUNT = 5
SAM_IDLE_COUNT = 6
SAM_NIGHT_COUNT = 4
