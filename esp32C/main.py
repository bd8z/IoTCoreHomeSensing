import os
import ssl

import ahtx0
import network
import ntptime
import ubinascii
import ujson
import utime
from machine import PWM, Pin, SoftI2C
from umqtt.simple import MQTTClient

cConfig_ = ujson.loads(open("commonConfig.json").read())
uConfig_ = ujson.loads(open("uniqueConfig.json").read())

hardwareName = str(os.uname().machine.split(" ")[-1])
for key in cConfig_["harwareSetting"]:
    nm = str(key["name"])
    print(nm,hardwareName)
    if nm == hardwareName:
        hwSetting_ = key
        break
i2c = SoftI2C(sda=Pin(hwSetting_["i2CPin_SDA"]), scl=Pin(hwSetting_["i2CPin_SCL"]))



def playsound(frq, uConfig=uConfig_,hwSetting=hwSetting_):
    if bool(uConfig["PiezoSpeaker"]):
        pwm1 = PWM(Pin(hwSetting["beepPin"]), freq=frq, duty_u16=32768)  # create PWM object from a pin
        freq = pwm1.freq()
        utime.sleep(0.1)
        pwm1.deinit()


def scani2c(i2c_=i2c):
    print("Scan i2c bus...")
    devices = i2c_.scan()
    if len(devices) == 0:
        print("No i2c device !")
    else:
        print("i2c devices found:", len(devices))

        for device in devices:
            print("Decimal address: ", device, " | Hexa address: ", hex(device))


class myTimer:
    def __init__(self, timeerInterval):
        self.DETECT_DOOR_OPENTIME = timeerInterval
        self.timerStartTime = utime.mktime(utime.localtime())

    def forceReset(self):
        self.timerStartTime = utime.mktime(utime.localtime())

    def checkIsTimeReach(self):
        if ((utime.mktime(utime.localtime()) - self.timerStartTime)) <0:
            self.timerStartTime = utime.mktime(utime.localtime())
            print("Local Time Force Reset")
        return (utime.mktime(utime.localtime()) - self.timerStartTime) > self.DETECT_DOOR_OPENTIME


class openDetect:
    def __init__(self, i2c_ = i2c, uConfig=uConfig_):
        self.i2c_t = i2c_
        self.DETECT_DOOR_OPENTHRESH = 1.0
        self.average_init_dist = 0
        self.DoorSensorEnable = bool(uConfig["DoorSensor"])

    def getDistance(self):
        utime.sleep(0.1)
        data1 = list(self.i2c_t.readfrom_mem(0x40, 0x5E, 2))
        dist1 = ((data1[0] * 16 + data1[0]) / 16) / 4
        return dist1

    def initLearn(self):
        if self.DoorSensorEnable:
            num = 10
            for i in range(num):
                self.average_init_dist += self.getDistance() / num
            print("initial learned distance:" + str(self.average_init_dist))
        else:
            pass

    def checkIsDoorOpen(self):
        if self.DoorSensorEnable:
            dis_t = abs(self.getDistance() - self.average_init_dist)
            r_ = dis_t > self.DETECT_DOOR_OPENTHRESH
            if r_:
                print("dis_t:" + str(dis_t))
            return r_
        else:
            return False  # Door Sensor is not enabled, always return False

def initReadyWait():
    utime.sleep(3)
    print("--ready--")


def playDiag():
    playsound(1500)
    utime.sleep(0.1)
    playsound(2300)
    utime.sleep(0.1)
    playsound(1500)
    utime.sleep(0.1)
    playsound(2300)
    utime.sleep(0.1)


def conncet_wifi(cConfig = cConfig_):
    wlan = network.WLAN(network.STA_IF)
    wifi_access_point = cConfig["iotSetting"]["wifiSSID"]
    wifi_password = cConfig["iotSetting"]["wifiPassword"]
    wlan.active(False)
    utime.sleep_ms(1000)
    wlan.active(True)
    utime.sleep_ms(1000)
    retry = 10
    while retry > 0:
        wlan.connect(wifi_access_point, wifi_password)
        timeout = 10
        while not wlan.isconnected() and timeout > 0:
            utime.sleep_ms(1000)
            timeout -= 1
        if not wlan.isconnected():
            pass
        if wlan.isconnected():
            break
        retry -= 1


def getMesassages(dCount,i2c_ = i2c):
    sensor = ahtx0.AHT10(i2c_)
    temp = 0
    hmid = 0
    avenum = 10
    voltage = 0
    for i in range(avenum):
        hmid += (sensor.relative_humidity) / avenum
        temp += (sensor.temperature) / avenum
    di = 0.81 * temp + 0.01 * hmid * (0.99 * temp - 14.3) + 46.3
    re_ = {
        "temp": temp,
        "hmid": hmid,
        "di": di,
        "voltage": voltage,
        "doorOpenSecCount": dCount,
    }

    Msg = ujson.dumps(re_)
    print("Msg: ", Msg)
    return Msg


def mqtt_setup(hwSetting = hwSetting_):
    mac = ubinascii.hexlify(network.WLAN().config("mac"), ":").decode()
    clientID = hwSetting["clientPrefix"] + mac

    def get_ssl_context():
        keyfile = "/certs/private.der"
        certfile = "/certs/certificate.der"
        cafile = "/certs/routeca.der"

        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.verify_mode = ssl.CERT_REQUIRED
        context.load_verify_locations(cafile=cafile)
        context.load_cert_chain(certfile, keyfile)
        return context

    iot_core_endpoint = "sampledomain.iot.ap-northeast-1.amazonaws.com"
    mqtt_topic = "dt/homeCtrl/tokyo/"
    ssl_context = get_ssl_context()

    # mqtt connect
    mqtt_client_id = clientID
    print("mqtt_client_id: ", mqtt_client_id)
    mqtt = MQTTClient(
        mqtt_client_id, iot_core_endpoint, port=8883, keepalive=60, ssl=ssl_context
    )

    return mqtt, (mqtt_topic + mqtt_client_id)


# Configuration
mqtt_, topic_ = mqtt_setup()
iotTimerObj = myTimer(180)
iotTimerObj.forceReset()
IS_FIST_RUN = True

initReadyWait()
scani2c()
odObj = openDetect()
doorTimerObj = myTimer(30)
INITALLEEANED = False
DIAG = False
doorOpenSecCount = 0

while True:
    if not (INITALLEEANED):
        # initial learn
        odObj.initLearn()
        INITALLEEANED = True

    # check Trigger
    if odObj.checkIsDoorOpen():
        if not (DIAG):
            doorTimerObj.forceReset()
        DIAG = True
        doorOpenSecCount += 1

    if (doorTimerObj.checkIsTimeReach()) and DIAG:
        if not (odObj.checkIsDoorOpen()):
            doorTimerObj.forceReset()
            DIAG = False
        else:
            playDiag()

    if iotTimerObj.checkIsTimeReach() or IS_FIST_RUN:
        try:
            # wifi
            msg_ = getMesassages(doorOpenSecCount)
            conncet_wifi()
            ntptime.settime()

            mqtt_.connect()
            mqtt_.publish(topic=topic_, msg=msg_, qos=0)
            iotTimerObj.forceReset()
            IS_FIST_RUN = False
            doorOpenSecCount = 0

        except Exception as e:
            utime.sleep_ms(100)
            print("Error: ", e)
    else:
        pass
    utime.sleep(1)