import party from "../data/party.json";
import { loopingScene } from "./looping-scene";

export const parkParty = loopingScene(party, "party", "party-decor", "party-guest");
