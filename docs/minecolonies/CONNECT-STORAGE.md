# Connect your Refined Storage to the Warehouse

Both add-on mods are installed (`ADDONS.md`). With this link the couriers take goods out of your network and put goods in. It takes about 5 minutes once the Warehouse stands.
Every step was done and photographed in a real game client with this building pack on 2026-12-24.

![The cable path, the ground cut open](connect-storage/cables.webp)
*(The ground is cut open here only to show the cables.)*

1. **Have ready:** a running Refined Storage network (a Controller with power, and a Disk Drive with a disk that has room), some **Cables** and one **Grid for Colonist**.
2. **Make the Grid for Colonist** in a crafting table, in any order: one **Grid** (from Refined Storage, any colour), one **Advanced Processor** and one **Warehouse** block. The
   Warehouse block is used up, so make a second one. Do not take the one that stands in your base.
   ![Recipe](connect-storage/craft.webp)
3. **Find the free spot.** In the floor of the Warehouse, 2 blocks in front of its hut block, is a square of yellow and black blocks. The block in the **middle** of that square is the free spot.
   ![Free spot](connect-storage/square.webp)
4. **Dig out the middle block and the 2 blocks below it**, straight down. Leave the yellow and black blocks alone. **Put a Cable into each of the 3 holes**, from the bottom up. The top cable
   is level with the floor.
5. **From the lowest cable, dig sideways** under the floor to your network, and lay cables all the way. Do not go sideways any higher: at the next upgrade the builders fill that layer with earth.
6. **Put the Grid for Colonist on the top cable** and right-click it. It still says "Not linked". That is normal.
   ![In place](connect-storage/placed.webp) ![Not linked](connect-storage/notlinked.webp)
7. **Link it, by day:** right-click the hut block of the Warehouse, click the lowest tab on the left, **Network Storage**, then the button **Refresh**.
   ![Refresh](connect-storage/refresh.webp)
8. **Check:** the tab now lists "Grid for Colonist", and the block itself says "Linked with:" and three numbers. Done.
   ![Listed](connect-storage/listed.webp) ![Linked](connect-storage/linked.webp)

## Nothing in the list?
- **Wait for the day.** At night the couriers sleep, and Refresh finds nothing. By day, wait until a courier walks through the Warehouse and click Refresh again. It also links by itself, by day,
  mostly within 3 minutes.
- **Only if your network has a Security Manager:** the owner of the colony needs a Security Card with **Insert** and **Extract** switched on.
- **Only if the Warehouse stood there before the mods came:** an operator types once `/minecolonies colony requestsystem-reset 1` (1 is the number of your colony; `/minecolonies colony list`
  shows it). Without it the couriers do fetch goods, but the network does not craft missing things for them.

## Good to know
- The tab "Network Storage" shows only the link, not the goods. What is in the network you see in a normal **Grid**.
  ![Goods in a Grid](connect-storage/goods.webp)
- Everything the couriers bring goes into the network first, food too. Only when the network has no room does it go into the racks. So give the network enough room.
- If a courier stands in front of the hut block, their window opens instead. Click the hut block from above, or wait a moment.
- The link stays when you leave the game, and also when the Warehouse gets a higher level.
