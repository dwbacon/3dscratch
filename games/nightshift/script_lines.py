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
    ("marla_late_3", "marla", "It's twenty-eight years tonight. I forgot. How did I forget?"),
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
    ("ray_hunt_3", "ray", "Twenty-eight years. Twenty-eight years I waited for you."),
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
    ("radio_news_1", "radio", "Twenty-eight years ago tonight, a clerk was killed on Route nine."),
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
    # ==== round3 STORY ====
    # ---- rent (Sam's opening, the money goal)
    ("sam_rent_1", "sam", "Rent's a hundred and eighty. Cash, by morning, or Pruitt changes the locks."),
    ("sam_rent_2", "sam", "Twenty-three in my wallet. Paycheck at six. Tips do the rest."),
    ("sam_rent_made", "sam", "That's rent. I actually made rent."),
    ("sam_rent_short", "sam", "Still short on rent. Smile at people. Tips."),
    ("sam_rent_docked", "sam", "Docked. Great. There goes rent."),
    ("marla_intro_8", "marla", "Tips are yours. Drive-offs come out of your pay. Don't make that face."),
    ("end_rent_yes", "sam", "I paid Pruitt at eight. Cash. Some of it was still wet."),
    ("end_rent_no", "sam", "I was short on rent. I slept in the car that month. It wasn't the worst thing that happened that week."),
    # ---- the one real call (after the spam calls)
    ("call_breath_1", "sam", "Last Stop, this is Sam."),
    ("call_breath_2", "sam", "Hello? I can hear rain. You're outside."),
    ("call_breath_3", "ray", "Is Danny on tonight?"),
    ("call_breath_4", "sam", "They hung up. The rain on their end sounded close."),
    # ---- the store starts to change (ANOMALY voices the seen/fix/dread lines)
    ("sam_an_many", "sam", "It's getting worse. The store doesn't want to be a store."),
    ("sam_nurse", "sam", "Pump four. That's where I keep seeing him. The old man."),
    ("sam_storm_out", "sam", "And there goes the power. The storm. Breaker panel's in the office."),
    ("sam_storm_back", "sam", "Lights. Okay. Everybody stay calm. Mostly me."),
    ("sam_hunt_early", "sam", "He's coming. I can feel him getting closer."),
    ("sam_receipt_214", "sam", "It printed by itself. Two fourteen. No sale."),
    # ---- story items (inspect reactions, as the story assembles)
    ("sam_item_kid", "sam", "Danny grew up in here. Homework on the counter. Naps in the office."),
    ("sam_item_raincoat", "sam", "The raincoat in the photo. It's the same one."),
    ("sam_item_road", "sam", "He didn't die in here. He died out there. On the road."),
    ("sam_item_ray", "sam", "Ray didn't lose a son. He lost everything, in one night."),
    ("sam_item_box", "sam", "His things are in here. Half of them are missing."),
    ("sam_box_ray_1", "sam", "This box is addressed to Ray. In crayon. A kid's handwriting."),
    ("sam_box_ray_2", "sam", "No stamp. No return address. Something small rolls around inside."),
    # ---- radio stations
    ("radio_tune_oldies", "radio", "Oldies all night, ninety-nine point one."),
    ("radio_oldies_1", "radio", "That one's for the truckers out on nine. Here's another golden one."),
    ("radio_oldies_2", "radio", "Rain on the roof and a song on the radio. Can't beat it."),
    ("radio_oldies_3", "radio", "This one goes out to Ellen, from Ray. Nineteen eighty-four."),
    ("radio_tune_talk", "radio", "You're listening to Night Line. The phones are open."),
    ("radio_callin_1", "radio", "You're on Night Line. Go ahead, caller."),
    ("radio_callin_2", "caller", "My boy works nights. At a gas station."),
    ("radio_callin_3", "radio", "That's honest work, friend. You must be proud."),
    ("radio_callin_4", "caller", "He's late. He's always home by three."),
    ("radio_callin_5", "radio", "Where are you calling from tonight?"),
    ("radio_callin_6", "caller", "Route nine. There's a phone across the road. I can see him from here."),
    ("radio_callin_7", "radio", "Sir? Are you still there?"),
    ("radio_callin_8", "caller", "He's behind the counter. He doesn't look like Danny anymore."),
    ("sam_radio_callin", "sam", "That's here. He's talking about here."),
    ("radio_tune_weather", "radio", "Pine County weather, every fifteen minutes."),
    ("radio_weather_4", "radio", "Miller Creek has crested. Route nine is closed south of Last Stop."),
    ("radio_tune_a3", "kid", "Hello? Is this on?"),
    ("radio_a3_1", "kid", "Dad? It's raining again."),
    ("radio_a3_2", "kid", "I left my raincoat at the store."),
    ("radio_a3_3", "kid", "Can you come get me? It's two fourteen."),
    ("radio_a3_4", "kid", "I'm not mad, Dad. I'm just cold."),
    ("sam_radio_kid", "sam", "That's not a station. That's not a station."),
    # ---- Marla texts read out by Sam (rare; the texts themselves are MARLA_TEXTS)
    ("sam_marla_text", "sam", "Marla. Of course."),
    ("sam_marla_fire", "sam", "She's not going to fire me. She can't find anyone else."),
    # ---- grading / closing
    ("sam_closing_list", "sam", "Closing list. Mop, restroom, trash, pumps, doors, drawer, sign."),
    ("sam_closing_done", "sam", "Everything on the list. Marla can't say a word."),
    # ---- ending 5: THE LAST STOP (dread reaches 100)
    ("end_last_1", "sam", "The store folded shut around me, like a hand closing."),
    ("end_last_2", "sam", "At two fourteen every clock stopped. Mine too."),
    ("end_last_3", "sam", "I still work nights there. It's always raining. Someone is always about to come in."),
    ("end_dawn_kind_1", "sam", "Everything was back where it belonged. Even the raincoat, folded in the box."),
    ("end_dawn_kind_2", "sam", "Ray came in at dawn, soaked. I gave him the box. I gave him the coffee too."),
    # ==== end STORY ====
    # ==== round3 TRAFFIC ====
    ("car_pump_call", "sam", "Somebody's waiting at the pump. The console's on the counter."),
    ("car_driveoff_1", "sam", "Hey! Hey! ...He didn't pay. Marla's going to take that out of my check."),
    ("car_driveoff_2", "sam", "Another drive-off. Great. Rent's not paying itself."),
    ("car_honk_1", "sam", "Okay, okay. I'm moving."),
    ("car_truck_1", "sam", "Delivery truck. Out back, by the alley."),
    ("car_slow_1", "sam", "No headlights. He's barely moving. ...Why is he so slow?"),
    ("car_ghost_1", "sam", "That's the car from earlier. The one that broke down. ...Its lights are on. Nobody's in it."),
    # ==== end TRAFFIC ====
    # ==== round3 JOBS ====
    ("job_first_soda", "sam", "Somebody dropped a soda. Of course they did."),
    ("job_first_coffee", "sam", "Coffee on the floor. Mop and bucket."),
    ("job_first_mud", "sam", "Mud all the way in from the door. Broom first."),
    ("job_first_vomit", "sam", "Oh no. Oh, that's vomit. Mop. Lots of mop."),
    ("job_first_jar", "sam", "Pickle jar. Glass everywhere. Marla's taking that out of my pay."),
    ("job_first_piss", "sam", "Someone pissed everywhere. The seat, the floor. The smell."),
    ("job_first_boxes", "sam", "What knocked those over?"),
    ("job_first_misplaced", "sam", "Motor oil in the candy aisle. People."),
    ("job_first_toilet", "sam", "Restroom's gross. Spray bottle and a rag."),
    ("job_first_clog", "sam", "Toilet's clogged. Plunger's in the restroom."),
    ("job_first_mirror", "sam", "Somebody smeared the mirror."),
    ("job_first_graffiti", "sam", "Fresh graffiti in the stall. 'Ray was here.' Funny."),
    ("job_first_pot", "sam", "Coffee pot's empty. Night people need their coffee."),
    ("job_first_hotdog", "sam", "Hot dog roller's empty. Load it before they shrivel."),
    ("job_first_cig", "sam", "Cigarette wall's got holes. Restock it."),
    ("job_first_ice", "sam", "Ice chest out front is empty. In this weather."),
    ("job_first_windows", "sam", "The windows are filthy. Squeegee's out at the pumps."),
    ("job_first_flood", "sam", "Water's coming in under the back door. Push it to the drain."),
    ("job_first_window", "sam", "Was that a rock? The front window's gone. Plywood's in the back."),
    ("job_first_raccoon", "sam", "Something's in the stock room. Something small and angry."),
    ("job_raccoon_shoo", "sam", "Out! Go on! Shoo!"),
    ("job_window_done", "sam", "That'll hold. Ugly, but it'll hold."),
    ("job_flood_trip", "sam", "Water hit an outlet. Great."),
    ("job_rr_clean", "sam", "Restroom's clean. Nobody will ever thank me."),
    ("job_missed_call", "sam", "Missed it. If it matters, they'll call back."),
    ("job_lotto_request", "sam", "Scratch cards. The case is behind the counter."),
    ("job_first_winner", "sam", "Got a winning ticket to cash. Scan it at the lotto case first."),
    ("job_ticket_refuse", "sam", "Sorry. Can't pay that one out."),
    ("job_scratch_lose", "sam", "Nothing. Two bucks, gone."),
    ("job_breaker_wrong", "sam", "Wrong one. Think."),
    ("job_drawer_wrong", "sam", "That's not right. Marla's going to love that."),
    ("job_delivery_driver", "customer", "Got a delivery for you, left it in the back. Sign here."),
    ("job_delivery_sorted", "sam", "Sorted. Now the shelves out front."),
    ("job_delivery_done", "sam", "Delivery's done. My back is not."),
    ("job_box_ray", "sam", "This one says RAY. In crayon."),
    ("job_call_warranty_1", "phone_robot", "We've been trying to reach you about your car's extended warranty."),
    ("job_call_warranty_2", "phone_robot", "This is your final courtesy notice. Press one to speak to a specialist."),
    ("job_call_warranty_3", "sam", "I don't even own the car. It barely owns me."),
    ("job_call_prank_1", "phone_kid", "Hi, um, is your refrigerator running?"),
    ("job_call_prank_2", "sam", "We have eleven. They're all running."),
    ("job_call_prank_3", "phone_kid", "Then you better go catch them! Ha ha ha!"),
    ("job_call_wrong_1", "phone_man", "Rita's Pizza? I want a large, half pepperoni."),
    ("job_call_wrong_2", "sam", "This is a gas station."),
    ("job_call_wrong_3", "phone_man", "So no pizza? Do you sell pizza? Hello?"),
    ("job_call_survey_1", "phone_woman", "Hi! Do you have three minutes for a short survey on snack habits?"),
    ("job_call_survey_2", "phone_woman", "On a scale of one to ten, how much do you enjoy jerky?"),
    ("job_call_survey_3", "phone_woman", "Thank you! We're mailing you a five dollar gift card."),
    ("job_call_oldman_1", "phone_old", "Oh. A real voice. Sorry, I just wanted to hear somebody."),
    ("job_call_oldman_2", "phone_old", "My wife used to work nights. I can't sleep when it rains."),
    ("job_call_oldman_3", "phone_old", "You sound young. Be careful on that road out there."),
    ("job_call_oldman_4", "phone_old", "Thank you, son. Good night."),
    # ==== end JOBS ====
    # ==== round3 CUSTOMERS ====
    ("cust3_hurry_1", "customer", "Quick, please. I'm parked on the curb."),
    ("cust3_tired_1", "customer", "Long day. Long, long day."),
    ("cust3_card_1", "customer", "Card's fine."),
    ("cust3_cash_1", "customer", "Cash."),
    ("cust3_tip", "customer", "Keep the change."),
    ("cust3_short", "customer", "Hey. You shorted me."),
    ("cust3_over", "customer", "...Thanks."),
    ("cust3_overcharge", "customer", "That's not what it costs."),
    ("cust3_remind_1", "customer", "And the thing I asked for? Behind you?"),
    ("cust3_wrongpick_1", "customer", "No, not those."),
    ("cust3_wrongpick_2", "customer", "That's not what I said."),
    ("cust3_req_1", "customer", "And a pack of Reds."),
    ("cust3_req_2", "customer", "Pack of Golds, too."),
    ("cust3_req_3", "customer", "Menthol Greens, please."),
    ("cust3_req_4", "customer", "Whatever's cheapest. Pine Value?"),
    ("cust3_req_5", "customer", "And a Lucky 7s ticket."),
    ("cust3_req_6", "customer", "One Cash Blast. Feeling lucky."),
    ("cust3_req_7", "customer", "Gimme a Wild Cherry scratcher."),
    ("cust3_req_8", "customer", "And a propane exchange."),
    ("cust3_prepay_1", "customer", "And twenty on pump one."),
    ("cust3_prepay_2", "customer", "Put some on pump two, too."),
    ("cust3_prepay_3", "customer", "Pump three. Prepay."),
    ("cust3_prepay_4", "customer", "Gas on four, please."),
    ("cust3_karen_hi", "karen", "Finally. I've been standing here forever."),
    ("cust3_karen_coupon", "karen", "This coupon is fine. Expired is a suggestion."),
    ("cust3_karen_advert", "karen", "The sign outside says two for three dollars."),
    ("cust3_karen_scratch", "karen", "This ticket lost. I want my money back."),
    ("cust3_karen_comply", "karen", "Thank you. Was that so hard?"),
    ("cust3_karen_firm", "karen", "Unbelievable. I'm leaving a review."),
    ("cust3_karen_marla", "marla", "Put her on. Ma'am? No. Sam, never call me for this again."),
    ("cust3_karen_marla2", "marla", "Again? Handle it. I'm docking you for my time."),
    ("cust3_karen_leave", "karen", "I'll take my business elsewhere."),
    ("cust3_idiot_100", "customer", "Got change for a hundred? It's for the gum."),
    ("cust3_idiot_pump7", "customer", "Twenty on pump seven."),
    ("cust3_sam_pump7", "sam", "We have four pumps."),
    ("cust3_idiot_pump7b", "customer", "Then pump four. Seven minus three."),
    ("cust3_idiot_gascan", "customer", "You sell gas in a can? Like, already in it?"),
    ("cust3_sam_gascan", "sam", "The pumps are right outside."),
    ("cust3_idiot_key_1", "customer", "Can I get the bathroom key?"),
    ("cust3_idiot_key_2", "customer", "Sorry, the key again? It's locked."),
    ("cust3_idiot_key_3", "customer", "Okay, last time. The key?"),
    ("cust3_sam_key", "sam", "It's not locked. Pull, don't push."),
    ("cust3_idiot_shelf", "customer", "I put the thing back. Somewhere."),
    ("cust3_idiot_door_1", "customer", "Hey! You open? I see you in there!"),
    ("cust3_idiot_door_2", "customer", "I just need smokes, man! Come on!"),
    ("cust3_sam_door", "sam", "Sign says closed. Go home."),
    ("cust3_id_beer", "teen", "Just the beer."),
    ("cust3_id_show", "teen", "Here. That's me."),
    ("cust3_id_noid", "teen", "Left it in the car. I'm twenty-five, I swear."),
    ("cust3_id_ok", "teen", "Thanks, man."),
    ("cust3_id_refused_minor", "teen", "Come on! Everybody sells to me."),
    ("cust3_id_refused_adult", "teen", "I'm thirty-four. Are you serious?"),
    ("cust3_trooper_1", "trooper", "You sold beer to a minor tonight. That's a citation."),
    ("cust3_trooper_2", "trooper", "Fifty dollars. Next time it's the store's license."),
    ("cust3_trucker_1", "trucker", "Evening, kid. The usual. Jerky, two energy drinks."),
    ("cust3_trucker_2", "trucker", "You again. Still here? Good man."),
    ("cust3_trucker_tip", "trucker", "Keep it. Buy yourself a coffee."),
    ("cust3_nurse_1", "nurse", "Coffee, black. Twelve hours, and I'm on my way in."),
    ("cust3_nurse_2", "nurse", "You see the old man at pump four sometimes? Ray."),
    ("cust3_nurse_3", "nurse", "He lost his boy on this road. Twenty-eight years ago tonight."),
    ("cust3_nurse_4", "nurse", "Two fourteen in the morning. The driver never stopped."),
    ("cust3_nurse_5", "nurse", "Be kind to him if he comes in. Okay?"),
    ("cust3_old_1", "customer", "Exact change. I counted it in the car."),
    ("cust3_old_2", "customer", "Used to be a diner across the road. Long time ago."),
    ("cust3_drunk_1", "drunk", "Heyyy. Buddy. My buddy."),
    ("cust3_drunk_knock", "drunk", "Whoops. That was... that was there before."),
    ("cust3_drunk_sick", "drunk", "Where's your... oh no. Oh no."),
    ("cust3_drunk_2", "drunk", "One more. Of the beer. For the road."),
    ("cust3_drunk_refused", "drunk", "Fine! FINE. You'll see."),
    ("cust3_drunk_throw", "drunk", "Think you're better than me?!"),
    ("cust3_sam_cab", "sam", "I'll call you a cab. Sit on the bench outside."),
    ("cust3_thief_caught", "teen", "Okay, okay! Here. Jeez."),
    ("cust3_thief_run", "teen", "Later, loser!"),
    ("cust3_scam_qc_1", "customer", "Wait, can I get a twenty for these ones and this ten?"),
    ("cust3_scam_qc_ok", "customer", "Great. Pleasure doing business."),
    ("cust3_scam_qc_no", "customer", "Whatever. Forget it."),
    ("cust3_scam_fake", "customer", "Here's a fifty."),
    ("cust3_sam_fake", "sam", "The pen mark went dark. It's fake."),
    ("cust3_scam_fake_caught", "customer", "Huh. Somebody gave me that. I'll use my card."),
    ("cust3_scam_paid", "customer", "I already paid. I gave you a twenty, remember?"),
    ("cust3_scam_paid_tape", "customer", "You know what, never mind."),
    ("cust3_scam_return", "customer", "I want to return this. No, I don't have a receipt."),
    ("cust3_scam_coupon", "customer", "I've got a coupon. It's a little blurry."),
    ("cust3_scam_tag", "customer", "The tag on the shelf said ninety-nine cents."),
    ("cust3_sam_tag", "sam", "Shelf tag says eight ninety-nine."),
    ("cust3_scam_win", "customer", "Thanks!"),
    ("cust3_scam_lose", "customer", "Fine. Whatever."),
    ("cust3_kid_hi", "kid", "Um. Hi."),
    ("cust3_kid_1", "kid", "I have a dollar and... sixty. Is that enough?"),
    ("cust3_kid_thanks", "kid", "Really? Thank you, mister!"),
    ("cust3_kid_sad", "kid", "Oh. Okay. I'll put the soda back."),
    ("cust3_rude_1", "customer", "Yeah, I'm on the phone. Just ring it up."),
    ("cust3_rude_2", "customer", "Move it. I don't have all night."),
    ("cust3_rude_polite", "customer", "...Thanks, I guess."),
    ("cust3_rude_back", "customer", "Wow. I want your name."),
    ("cust3_rude_out", "customer", "I'm never coming here again."),
    ("cust3_lost_1", "customer", "My car just died at the pump. You know a tow?"),
    ("cust3_lost_tip", "customer", "Thank you. Here, for your trouble."),
    ("cust3_lost_no", "customer", "Great. Just great."),
    ("cust3_delivery_1", "customer", "Got a delivery for you. Left it out back."),
    ("cust3_delivery_2", "customer", "Paperwork's on the top box. Have a good one."),
    ("cust3_wrong_1", "customer", "Have you seen my boy?"),
    # ==== end CUSTOMERS ====
    # ==== round3 ANOMALY ====
    ("an_raincoat_seen", "sam", "The mop's gone. There's a little yellow raincoat on the hook where it hangs."),
    ("an_hint_lf", "sam", "Somebody's kid left this. Lost and found is in the office."),
    ("an_fix_first", "sam", "...it's back. Like it was never moved."),
    ("an_fix_1", "sam", "There. Back where it belongs."),
    ("an_fix_2", "sam", "Somebody's been missing this a long time."),
    ("an_fix_3", "sam", "I put it back. The whole room breathes out."),
    ("an_fix_4", "sam", "Back in the box. Sorry, kid."),
    ("an_take_1", "sam", "It's small. A kid's."),
    ("an_take_2", "sam", "It's still damp. Like he just set it down."),
    ("an_seen_cam", "sam", "That wasn't there a minute ago. I have to go get it."),
    ("an_cam_hint", "sam", "Something in here is wrong. The cameras might show me where."),
    ("an_figure_cam", "sam", "Someone's standing there. On the camera. Only on the camera."),
    ("an_figure_moved", "sam", "It moved. It's on another camera now."),
    ("an_figure_gone", "sam", "Gone. Just a glitch. Just a glitch."),
    ("an_block_register", "sam", "The drawer won't open. Every receipt just says two fourteen."),
    ("an_block_coffee", "sam", "It's pouring black water. Just black water."),
    ("an_block_phone", "sam", "Nothing on the line. Just rain."),
    ("an_shaking", "sam", "My hands won't stop shaking. I can't do this right now."),
    ("an_shelf", "sam", "That shelf moved. Shelves don't move."),
    ("an_sealed", "sam", "Where's the restroom door? There was a door here."),
    ("an_loop", "sam", "I just walked through here. I just walked through here."),
    ("an_clock", "sam", "Two fourteen. It's been two fourteen for a while now."),
    ("an_door", "sam", "That door doesn't go anywhere. It just brings you back."),
    ("an_dark", "sam", "The lights on that side are dead. The breaker's fine."),
    ("an_faces", "sam", "Their faces. Don't stare. Just ring them up."),
    ("an_double", "sam", "I just served him. He's in line again."),
    ("an_chair", "sam", "Who puts a chair up on the counter?"),
    ("an_handprint", "sam", "Small hands. On the inside of the glass."),
    ("an_stranger_1", "sam", "Someone was standing there. I'm sure someone was standing there."),
    ("an_stranger_2", "sam", "Nobody. Just the rain."),
    ("an_dread_30", "sam", "Something in here is wrong. I can feel it in my teeth."),
    ("an_dread_50", "sam", "I don't feel good. I really don't feel good."),
    ("an_dread_75", "sam", "I have to put it all back. Before it stays two fourteen for good."),
    # ==== end ANOMALY ====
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
     "PINE COUNTY RECORD - OCTOBER 19, 1998\n"
     "CLERK, 19, KILLED ON ROUTE 9 AFTER ROBBERY\n"
     "Daniel 'Danny' Kessler was working the night shift at the Last Stop "
     "station when a man in a dark hooded jacket emptied the register shortly before 2 a.m.\n"
     "Kessler followed him across the lot into the rain. At 2:14 a.m. he was struck on Route 9 "
     "by a southbound car. The driver did not stop. No arrests have been made.\n"
     "His father, Raymond, has managed the station for twenty years. "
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
    # ==== round3 STORY ====
    # ---- readable story items (inspect POV); read in any order, they assemble the story
    ("insp_staff_1985", "PHOTO, SUMMER 1985",
     "A faded color print in a cheap frame. The station looks new.\n"
     "A man in grease-stained coveralls leans on pump 4, grinning. RAY on the name patch.\n"
     "A little boy beside him in a yellow raincoat, hood up, in full sun.\n"
     "On the back: 'Ray + Danny (6). He won't take the raincoat off. - E.'"),
    ("insp_staff_1996", "EMPLOYEE OF THE MONTH, MARCH 1996",
     "A plaque by the register. The photo: a skinny teenager in the red vest, thumbs up, "
     "braces, a smear of motor oil on his cheek.\n"
     "DANIEL KESSLER - 'Always on time. Fixed the ice machine with a paper clip.'\n"
     "Someone has polished this plaque. Recently."),
    ("insp_staff_2001", "STAFF PHOTO, 2001",
     "Marla, younger and already tired, with two clerks you don't know.\n"
     "Next to it on the wall: a pale rectangle where another frame used to hang. "
     "The nail is still there."),
    ("insp_badge", "NAME BADGE (pinned to the corkboard)",
     "LAST STOP - ROUTE 9\n"
     "RAY KESSLER - MANAGER\n"
     "'Ask me about our coffee!'\n"
     "The pin is bent. Under it, in marker on the cork: 'since 1978'."),
    ("insp_bday_card", "BIRTHDAY CARD (desk drawer)",
     "A card with a cartoon tow truck. HAPPY 19th!\n"
     "'Kiddo - the Camaro's yours when you get it running. Don't tell your aunt.\n"
     "Proud of you every day. Lock the back door.\n"
     "- Dad'\n"
     "Dated September 1998. Never mailed. Never needed to be."),
    ("insp_mech_letter", "LETTER (pinned to the corkboard)",
     "PINE COUNTY TECHNICAL COLLEGE - AUTOMOTIVE PROGRAM\n"
     "Dear Daniel, we are pleased to offer you a place beginning Fall 1999.\n"
     "Someone has written across the top in blue pen: 'HE GOT IN.'"),
    ("insp_drawing", "CRAYON DRAWING (taped to the office wall)",
     "MY DADS STORE. Big green pumps, a yellow sun with sunglasses, rain anyway.\n"
     "A tall stick man and a small one in yellow, holding hands at pump 4.\n"
     "'DANNY AGE 7'. The tape has been replaced many times."),
    ("insp_logbook", "SHIFT LOGBOOK, 1998",
     "OCT 15 - D. close. Drawer +$2. Ice machine fixed AGAIN.\n"
     "OCT 16 - D. close. Drawer short $4, sorry dad, I'll cover it.\n"
     "OCT 17 - D. close. R. off (asked D. to cover).\n"
     "The rest of the page is empty. At the bottom, in different, shakier ink, much later:\n"
     "'I should have closed. - R.'"),
    ("insp_marla_letter", "LETTER (in a filing box, unsent)",
     "'Ray - I can't keep you on the schedule. You know why. Customers are scared, "
     "and I can't pay two of us to stand at pump 4 in the rain.\n"
     "The shed is yours as long as you need it. Please take your medicine.\n"
     "I miss him too. - Marla'"),
    ("insp_lost_found_log", "LOST & FOUND LOG (clipboard)",
     "UMBRELLA, blue - claimed\n"
     "SUNGLASSES - unclaimed\n"
     "RAINCOAT, child size, yellow - unclaimed (OCT 99)\n"
     "RAINCOAT, child size, yellow - unclaimed (OCT 01)\n"
     "RAINCOAT, child size, yellow - (OCT 04) SAME ONE??\n"
     "Rule from Marla at the top: 'Junk goes IN the box. Nobody keeps anything.'"),
    ("insp_receipts", "RECEIPT SPIKE",
     "Old receipts speared on a nail. The bottom one has gone brown.\n"
     "OCT 17 98   02:14   REG 01\n"
     "*** NO SALE ***\n"
     "Somebody opened the drawer at 2:14 and took nothing out."),
    ("insp_police_card", "BUSINESS CARD (taped by the phone)",
     "DET. L. HOLLIS - PINE COUNTY SHERIFF\n"
     "On the back, in pen: 'Marla - if Ray comes around confused, call me, not 911. "
     "He's not dangerous. He's grieving. - L.'"),
    ("insp_flyer", "FLYER (taped inside the front window)",
     "HIT AND RUN - ROUTE 9 - OCTOBER 17, 1998, 2:14 A.M.\n"
     "Did you see a southbound car with front-end damage that night?\n"
     "Daniel Kessler, 19, was struck outside the Last Stop station.\n"
     "The driver did not stop. CALL PINE COUNTY SHERIFF.\n"
     "The tape is new. The paper isn't."),
    ("insp_witness", "POLICE POSTER (back room wall)",
     "WITNESS WANTED - ARMED ROBBERY\n"
     "Last Stop, Route 9. Oct 17, 1998, approx. 1:50 a.m.\n"
     "Male, about 5'10\", dark hooded jacket. Fled on foot across Route 9.\n"
     "$5,000 REWARD offered by the family."),
    ("insp_memorial_card", "LAMINATED CARD (on the window sill)",
     "It must have blown in from the little cross at the edge of the lot.\n"
     "DANNY 1979 - 1998\n"
     "SLOW DOWN. SOMEBODY'S SON.\n"
     "A child's sticker of a race car is stuck in the corner."),
    ("insp_box_danny", "BOX (back room shelf)",
     "Cardboard, soft with age. Ray's block capitals: DANNY - DO NOT THROW OUT.\n"
     "Inside: a name tag, a wrench set, a deflated birthday balloon, a coloring book.\n"
     "And empty spaces, shaped like things that should be here: a small coat, "
     "a drawing, a pair of sneakers, a toy car."),
    ("insp_height_marks", "PENCIL MARKS (back room door frame)",
     "Lines on the door frame, each with a name and a year.\n"
     "D. 4 yrs ... D. 7 ... D. 10 (broke arm) ... D. 13 ... D. 16 TALLER THAN DAD!\n"
     "Somebody painted the frame once and carefully painted around them."),
    ("insp_punch_card", "COFFEE PUNCH CARD (by the coffee machine)",
     "BUY 9 GET THE 10TH FREE. Name: RAY K.\n"
     "Nine holes punched. Under the tenth, in a teenager's handwriting: 'on me, dad'.\n"
     "The tenth hole was never punched."),
    ("insp_cooler_sticker", "STICKER (cooler door, low down)",
     "At a six-year-old's eye level: a scratched-up sticker of a yellow race car.\n"
     "Under it, scratched into the frame with a key: DANNY WAS HERE."),
    ("insp_ray_note", "NOTE (stuffed behind the radio)",
     "Pencil on the back of a gas receipt, careful letters:\n"
     "'Night Line - call at 11:30. Ask if anyone saw him. Ask if anyone saw the car.'\n"
     "There are years of these, folded small."),
    ("note_box_ray", "DELIVERY BOX (addressed in crayon)",
     "No label from the truck. No stamp.\n"
     "TO: RAY. AT THE STORE.\n"
     "The letters are crayon, big and wobbly. The R is backwards.\n"
     "Inside, wrapped in a page from a coloring book: a toy car with a cracked windshield."),
    # ==== end STORY ====
    # ==== round3 TRAFFIC ====
    # ==== end TRAFFIC ====
    # ==== round3 JOBS ====
    ("job_note_ray_card", "SCRATCH CARD (back, pencil)", "Careful old-man capitals, pressed hard:\n'IF YOU SEE MY SON TELL HIM THE CAMARO RUNS NOW. I FIXED IT. - R.K.'\nThe card is a Lucky 7s from 1998. It was never scratched."),
    # ==== end JOBS ====
    # ==== round3 CUSTOMERS ====
    # ==== end CUSTOMERS ====
    # ==== round3 ANOMALY ====
    # ==== end ANOMALY ====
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
     "He saw the man who took his son, twenty-eight years ago, on a night just like this."),
    (4, "ARRESTED",
     "The sirens came at dawn. They weren't for Ray.\n"
     "Three people called the police about the clerk at Last Stop.\n"
     "From the trees behind the station, an old man watched them take you away."),
    (5, "THE LAST STOP",
     "The store folded shut around you like a hand.\n"
     "At 2:14 every clock stopped, and the rain kept falling on the same minute.\n"
     "In the morning Dale found the doors locked from the inside and the coffee still warm.\n"
     "The night clerk at Last Stop is always new. Nobody remembers hiring you."),
]

# gentler dawn (ending 1 variant): every piece of Danny put back + the photo found
DAWN_KIND = ("DAWN - PUT BACK",
             "At six the rain stopped. Everything in the store was where it belonged.\n"
             "The yellow raincoat lay folded in the box in the back, with the drawing and the little shoes.\n"
             "Ray came to the door at first light, soaked through. You let him in.\n"
             "You gave him the box, and a coffee. The tenth one. On you.")

# Marla's texts (HUD pop-up "MARLA: ..."; story picks them by id; not voiced)
MARLA_TEXTS = [
    ("mt_hello", "You clocked in. Wow. Gold star."),
    ("mt_coffee", "Coffee is free for YOU. Not for your friends."),
    ("mt_restock", "Aisle 2. Today. Not 'in a sec'."),
    ("mt_recital", "My kid's recital is at 9am and I'm up texting a gas station."),
    ("mt_wine", "Out of wine. Out of patience. Out of ideas."),
    ("mt_lostfound", "Lost & found box is in the office. Customer junk goes IN it."),
    ("mt_cam4", "Why is camera 4 showing a kid?"),
    ("mt_cam4_2", "Never mind. Camera 4 is fine. I need sleep."),
    ("mt_close", "Closing at 1. If the OPEN sign is on at 1:01 I will know."),
    ("mt_ray", "If Ray knocks, don't open. I mean it. Call me."),
    ("mt_phone_dying", "Phone's dying. Lock up. Don't be a hero."),
    ("mt_driveoff_1", "Pump drive-off. That's coming out of your check."),
    ("mt_driveoff_2", "ANOTHER drive-off? Watch the pumps, not the ceiling."),
    ("mt_complaint_1", "1-star review: 'clerk had attitude'. Fix your face."),
    ("mt_complaint_2", "Second complaint tonight. Do you want this job?"),
    ("mt_slow", "3 people in line on camera. Register. NOW."),
    ("mt_bathroom", "Camera says you've been in the bathroom 6 minutes."),
    ("mt_mess", "Floor looks like a crime scene on camera. Mop."),
    ("mt_mess_2", "If Dale opens to that mess I'm docking YOU."),
    ("mt_drawer", "If the drawer is short again you're done."),
    ("mt_minor", "You sold beer to a KID? Do you know what that fine costs?"),
    ("mt_shoplift", "Kid walked out with candy on camera 3. That's on you."),
    ("mt_praise", "Store looks good. Don't let it go to your head."),
    ("mt_praise_tips", "Trucker called. Said you're 'a good kid'. Weird. Keep it up."),
    ("mt_sick", "You look sick on camera. Don't puke on the register."),
    ("mt_chair", "Why is there a chair on the counter??"),
    ("mt_shelves", "Who moved the shelves? Those are BOLTED DOWN."),
    ("mt_window", "The front window??? Board it up. Plywood's in the back."),
    ("mt_fire", "Honestly I should fire you. I'm too tired to find anyone else."),
    ("mt_rent", "Paycheck's at 6. If you're still employed at 6."),
    ("mt_karen", "That lady called ME. At HOME. Thanks."),
    ("mt_closing", "Closing list is on the clipboard. ALL of it."),
    ("mt_danny", "Don't touch the box in the back. Please. It's Ray's."),
    ("mt_sorry", "Sorry. Long day. Long twenty-eight years. Goodnight."),
]
MARLA_TEXT_COUNT = len(MARLA_TEXTS)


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
