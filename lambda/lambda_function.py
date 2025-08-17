import json
from datetime import datetime, timedelta

import boto3

client = boto3.client('ssm')
CwClient = boto3.client('cloudwatch')

# Function to convert seconds to datetime
def seconds_to_datetime(seconds):
    return str(datetime.fromtimestamp(seconds)+timedelta(hours=9))


def lambda_handler(event, context):
    # TODO implement
    print(event)
    deviceID = event["deviceID"].replace(":", "")
    timeStamp = event.get("timeStamp")
    if timeStamp:
        dt = seconds_to_datetime(int(timeStamp) / 1000)
        client.put_parameter(Name=f"{deviceID}_timeStamp", Value=str(dt), Type='String', Overwrite=True)

    # Store all event keys except deviceID and timeStamp in SSM
    for key, value in event.items():
        if key not in ["deviceID", "timeStamp"]:
            client.put_parameter(Name=f"{deviceID}_{key}", Value=str(value), Type='String', Overwrite=True)

    # CloudWatch metrics mapping
    metric_map = {
        "temp": {"MetricName": "roomTemp01(deg)", "Unit": "None"},
        "hmid": {"MetricName": "roomHumid01(%)", "Unit": "None"},
        "voltage": {"MetricName": "deviceVoltage(V)", "Unit": "None"},
    }
    metric_data = []
    for key, value in event.items():
        if key in ["deviceID", "timeStamp"]:
            continue
        meta = metric_map.get(key)
        metric_name = meta["MetricName"] if meta else key
        unit = meta["Unit"] if meta else "None"
        try:
            metric_value = float(value)
        except (ValueError, TypeError):
            continue
        metric_data.append({
            'MetricName': metric_name,
            'Dimensions': [{'Name': 'roomEnv', 'Value': deviceID}],
            'Unit': unit,
            'Value': metric_value
        })
    if metric_data:
        CwClient.put_metric_data(MetricData=metric_data, Namespace='SampleNameSpace')

    return {
        'statusCode': 200,
        'body': json.dumps('Hello from Lambda!')
    }
